"""
signal / scraper
----------------
Fetches hotel reviews via Google Places API, extracts WiFi quality signals
using Claude, and stores structured results in SQLite.

Usage:
    python scraper.py search "Portland OR hotels"
    python scraper.py scrape --place-id ChIJXXXXXXXX
    python scraper.py results [--city "Portland"] [--min-speed 100] [--tag remote-work]
    python scraper.py export ../web/src/data/hotels.json

Requires:
    GOOGLE_PLACES_API_KEY   — Google Cloud Console → Places API
    ANTHROPIC_API_KEY       — console.anthropic.com
"""

import os
import re
import json
import time
import sqlite3
import hashlib
import httpx
import click
import anthropic
from datetime import datetime
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import print as rprint

console = Console()

DB_PATH = Path("hotel_wifi.db")
GOOGLE_PLACES_BASE = "https://maps.googleapis.com/maps/api/place"


# ─── Database ─────────────────────────────────────────────────────────────────

def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS hotels (
            id              TEXT PRIMARY KEY,
            place_id        TEXT UNIQUE,
            name            TEXT NOT NULL,
            address         TEXT,
            city            TEXT,
            lat             REAL,
            lng             REAL,
            price_level     INTEGER,
            google_rating   REAL,
            total_reviews   INTEGER,
            scraped_at      TEXT
        );

        CREATE TABLE IF NOT EXISTS reviews (
            id              TEXT PRIMARY KEY,
            hotel_id        TEXT REFERENCES hotels(id),
            source          TEXT,
            author          TEXT,
            rating          INTEGER,
            text            TEXT NOT NULL,
            published_at    TEXT,
            contains_wifi   INTEGER DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS wifi_signals (
            id                TEXT PRIMARY KEY,
            hotel_id          TEXT REFERENCES hotels(id),
            review_id         TEXT REFERENCES reviews(id),
            speed_mbps        REAL,
            speed_confidence  TEXT,
            sentiment         TEXT,
            sentiment_score   REAL,
            keywords          TEXT,
            raw_mention       TEXT,
            extracted_at      TEXT
        );

        CREATE TABLE IF NOT EXISTS hotel_wifi_summary (
            hotel_id        TEXT PRIMARY KEY REFERENCES hotels(id),
            avg_speed_mbps  REAL,
            min_speed_mbps  REAL,
            max_speed_mbps  REAL,
            wifi_sentiment  TEXT,
            sentiment_score REAL,
            signal_count    INTEGER,
            use_case_tags   TEXT,
            wifi_score      INTEGER,
            updated_at      TEXT
        );
    """)
    conn.commit()
    conn.close()


def make_id(*parts) -> str:
    return hashlib.md5("|".join(str(p) for p in parts).encode()).hexdigest()[:16]


# ─── Google Places API ─────────────────────────────────────────────────────────

def places_search(query: str, api_key: str) -> list[dict]:
    """Text search for hotels matching query."""
    params = {
        "query": query,
        "type": "lodging",
        "key": api_key,
    }
    resp = httpx.get(f"{GOOGLE_PLACES_BASE}/textsearch/json", params=params, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    if data.get("status") not in ("OK", "ZERO_RESULTS"):
        raise RuntimeError(f"Places API error: {data.get('status')} — {data.get('error_message', '')}")

    return data.get("results", [])


def place_details(place_id: str, api_key: str) -> dict:
    """Fetch full place details including up to 5 reviews (Google free tier limit)."""
    params = {
        "place_id": place_id,
        "fields": "name,formatted_address,geometry,price_level,rating,user_ratings_total,reviews",
        "key": api_key,
    }
    resp = httpx.get(f"{GOOGLE_PLACES_BASE}/details/json", params=params, timeout=15)
    resp.raise_for_status()
    data = resp.json()

    if data.get("status") != "OK":
        raise RuntimeError(f"Place details error: {data.get('status')}")

    return data.get("result", {})


# ─── WiFi Extraction (Claude) ──────────────────────────────────────────────────

EXTRACT_SYSTEM = """You are a data extraction engine. Your only job is to analyze hotel reviews
and extract WiFi quality signals. Return ONLY valid JSON — no explanation, no markdown fences.

For each review, extract:
- speed_mbps: numeric speed if mentioned (e.g. "100 Mbps" → 100, "1 gig" → 1000, null if not mentioned)
- speed_confidence: "measured" (guest ran a speed test), "estimated" (guest approximated), "inferred" (implied fast/slow), or null
- sentiment: "excellent" | "good" | "acceptable" | "poor" | "terrible" | null (null if WiFi not mentioned)
- sentiment_score: float -1.0 to 1.0 (null if WiFi not mentioned)
- keywords: array of WiFi-related phrases found (empty array if none)
- raw_mention: the exact sentence(s) mentioning WiFi (null if none)
- wifi_mentioned: boolean

Return a JSON array, one object per review, in the same order as input."""


def extract_wifi_signals(reviews: list[dict], client: anthropic.Anthropic) -> list[dict]:
    """Run Claude extraction on a batch of review texts."""
    if not reviews:
        return []

    review_payload = [
        {"index": i, "text": r["text"][:800]}
        for i, r in enumerate(reviews)
    ]

    message = client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=2000,
        system=EXTRACT_SYSTEM,
        messages=[{
            "role": "user",
            "content": f"Extract WiFi signals from these {len(reviews)} hotel reviews:\n\n{json.dumps(review_payload, indent=2)}"
        }]
    )

    raw = message.content[0].text.strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)

    return json.loads(raw)


# ─── Use Case Tagging ──────────────────────────────────────────────────────────

def infer_use_case_tags(
    avg_speed: float | None,
    sentiment: str | None,
    hotel_name: str,
    address: str
) -> list[str]:
    tags = []
    name_lower = (hotel_name + " " + address).lower()

    if avg_speed:
        if avg_speed >= 300:
            tags.append("gigabit-tier")
        if avg_speed >= 100:
            tags.append("remote-work")
        if avg_speed < 50:
            tags.append("limited-bandwidth")

    if sentiment in ("excellent", "good"):
        tags.append("reliable")
    elif sentiment in ("poor", "terrible"):
        tags.append("avoid-for-work")

    if any(k in name_lower for k in ["hostel", "inn", "motel", "lodge", "budget"]):
        tags.append("hiker-friendly")

    if any(k in name_lower for k in ["hostel", "motel", "inn", "suites", "express"]):
        tags.append("budget")

    return list(dict.fromkeys(tags))  # deduplicate, preserve order


def compute_wifi_score(
    avg_speed: float | None,
    sentiment_score: float | None,
    signal_count: int
) -> int:
    """0–100 composite WiFi score."""
    if not avg_speed and sentiment_score is None:
        return 0

    speed_score = min(50, int(avg_speed / 12)) if avg_speed else 0
    sent_score  = int((sentiment_score + 1) / 2 * 40) if sentiment_score is not None else 0
    confidence  = min(10, signal_count * 2)

    return min(100, speed_score + sent_score + confidence)


# ─── Core Pipeline ─────────────────────────────────────────────────────────────

def scrape_hotel(
    place_id: str,
    google_key: str,
    claude_client: anthropic.Anthropic,
    source: str = "google"
) -> tuple[str, int]:
    conn = get_db()

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("Fetching place details...", total=None)
        details = place_details(place_id, google_key)
        progress.update(task, description=f"[green]✓[/] {details['name']}")

        hotel_id = make_id(place_id)
        addr = details.get("formatted_address", "")
        city = addr.split(",")[-3].strip() if len(addr.split(",")) >= 3 else ""
        geo  = details.get("geometry", {}).get("location", {})

        conn.execute("""
            INSERT OR REPLACE INTO hotels
            (id, place_id, name, address, city, lat, lng, price_level, google_rating, total_reviews, scraped_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            hotel_id, place_id, details["name"], addr, city,
            geo.get("lat"), geo.get("lng"),
            details.get("price_level"),
            details.get("rating"),
            details.get("user_ratings_total"),
            datetime.utcnow().isoformat()
        ))
        conn.commit()

        progress.update(task, description="Storing reviews...")
        raw_reviews = details.get("reviews", [])
        db_reviews  = []

        for r in raw_reviews:
            text = r.get("text", "").strip()
            if not text:
                continue
            review_id = make_id(hotel_id, r.get("author_name", ""), text[:50])
            wifi_hit  = bool(re.search(
                r"\bwifi?\b|wi-fi|internet|connection|bandwidth|mbps|upload|download|speed",
                text, re.I
            ))
            conn.execute("""
                INSERT OR IGNORE INTO reviews
                (id, hotel_id, source, author, rating, text, published_at, contains_wifi)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                review_id, hotel_id, source,
                r.get("author_name"), r.get("rating"), text,
                datetime.utcfromtimestamp(r.get("time", 0)).isoformat() if r.get("time") else None,
                int(wifi_hit)
            ))
            db_reviews.append({"id": review_id, "text": text})
        conn.commit()

        progress.update(task, description="Extracting WiFi signals with Claude...")
        if db_reviews:
            signals = extract_wifi_signals(db_reviews, claude_client)

            for i, sig in enumerate(signals):
                if not sig.get("wifi_mentioned"):
                    continue
                review_id = db_reviews[i]["id"]
                sig_id    = make_id(hotel_id, review_id, "signal")
                conn.execute("""
                    INSERT OR REPLACE INTO wifi_signals
                    (id, hotel_id, review_id, speed_mbps, speed_confidence,
                     sentiment, sentiment_score, keywords, raw_mention, extracted_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    sig_id, hotel_id, review_id,
                    sig.get("speed_mbps"),
                    sig.get("speed_confidence"),
                    sig.get("sentiment"),
                    sig.get("sentiment_score"),
                    json.dumps(sig.get("keywords", [])),
                    sig.get("raw_mention"),
                    datetime.utcnow().isoformat()
                ))
            conn.commit()

        progress.update(task, description="Computing WiFi summary...")
        signals_rows = conn.execute(
            "SELECT speed_mbps, sentiment_score, sentiment FROM wifi_signals WHERE hotel_id = ?",
            (hotel_id,)
        ).fetchall()

        speeds      = [r["speed_mbps"]     for r in signals_rows if r["speed_mbps"]     is not None]
        sent_scores = [r["sentiment_score"] for r in signals_rows if r["sentiment_score"] is not None]
        sentiments  = [r["sentiment"]       for r in signals_rows if r["sentiment"]]

        avg_speed    = round(sum(speeds)      / len(speeds),      1) if speeds      else None
        min_speed    = min(speeds)                                    if speeds      else None
        max_speed    = max(speeds)                                    if speeds      else None
        avg_sent     = round(sum(sent_scores) / len(sent_scores), 2) if sent_scores else None
        top_sentiment= max(set(sentiments), key=sentiments.count)    if sentiments  else None

        tags  = infer_use_case_tags(avg_speed, top_sentiment, details["name"], addr)
        score = compute_wifi_score(avg_speed, avg_sent, len(signals_rows))

        conn.execute("""
            INSERT OR REPLACE INTO hotel_wifi_summary
            (hotel_id, avg_speed_mbps, min_speed_mbps, max_speed_mbps,
             wifi_sentiment, sentiment_score, signal_count, use_case_tags, wifi_score, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            hotel_id, avg_speed, min_speed, max_speed,
            top_sentiment, avg_sent, len(signals_rows),
            json.dumps(tags), score,
            datetime.utcnow().isoformat()
        ))
        conn.commit()
        conn.close()

        progress.update(task, description=f"[green]✓[/] Done — WiFi score: {score}/100")

    return hotel_id, score


# ─── CLI ──────────────────────────────────────────────────────────────────────

@click.group()
def cli():
    """signal scraper — aggregate hotel WiFi quality from reviews."""
    init_db()


@cli.command()
@click.argument("query")
@click.option("--limit", default=10, help="Max results to show")
def search(query, limit):
    """Search for hotels. Returns Place IDs to use with scrape."""
    api_key = os.environ.get("GOOGLE_PLACES_API_KEY")
    if not api_key:
        rprint("[red]Error:[/] GOOGLE_PLACES_API_KEY not set")
        return

    with console.status(f"Searching for '{query}'..."):
        results = places_search(query, api_key)[:limit]

    if not results:
        rprint("[yellow]No results found.[/]")
        return

    table = Table(title=f"Results: {query}", show_lines=True)
    table.add_column("Name", style="bold")
    table.add_column("Address")
    table.add_column("Rating", justify="center")
    table.add_column("Price",  justify="center")
    table.add_column("Place ID", style="dim")

    for r in results:
        table.add_row(
            r.get("name", ""),
            r.get("formatted_address", "")[:55],
            str(r.get("rating", "—")),
            "💰" * r.get("price_level", 0) or "—",
            r.get("place_id", "")
        )

    console.print(table)
    rprint(f"\n[dim]Next:[/] python scraper.py scrape --place-id <PLACE_ID>")


@cli.command()
@click.option("--place-id", required=True, help="Google Place ID from search command")
def scrape(place_id):
    """Scrape a hotel by Place ID. Fetches reviews and extracts WiFi signals."""
    google_key    = os.environ.get("GOOGLE_PLACES_API_KEY")
    anthropic_key = os.environ.get("ANTHROPIC_API_KEY")

    if not google_key:
        rprint("[red]Error:[/] GOOGLE_PLACES_API_KEY not set")
        return
    if not anthropic_key:
        rprint("[red]Error:[/] ANTHROPIC_API_KEY not set")
        return

    claude   = anthropic.Anthropic(api_key=anthropic_key)
    hotel_id, score = scrape_hotel(place_id, google_key, claude)

    conn    = get_db()
    hotel   = conn.execute("SELECT * FROM hotels WHERE id = ?", (hotel_id,)).fetchone()
    summary = conn.execute("SELECT * FROM hotel_wifi_summary WHERE hotel_id = ?", (hotel_id,)).fetchone()
    signals = conn.execute("SELECT * FROM wifi_signals WHERE hotel_id = ?", (hotel_id,)).fetchall()
    conn.close()

    rprint(f"\n[bold]{hotel['name']}[/]")
    rprint(f"[dim]{hotel['address']}[/]")

    if summary:
        color = "green" if score >= 70 else "yellow" if score >= 40 else "red"
        rprint(f"\nWiFi score:  [{color}]{score}/100[/]")
        if summary["avg_speed_mbps"]:
            rprint(f"Avg speed:   {summary['avg_speed_mbps']} Mbps  "
                   f"(min {summary['min_speed_mbps']} / max {summary['max_speed_mbps']})")
        rprint(f"Sentiment:   {summary['wifi_sentiment'] or 'unknown'}")
        tags = json.loads(summary["use_case_tags"] or "[]")
        if tags:
            rprint(f"Tags:        {', '.join(tags)}")

    if signals:
        rprint(f"\n[bold]WiFi mentions ({len(signals)}):[/]")
        for s in signals:
            speed_str = f"{s['speed_mbps']} Mbps" if s["speed_mbps"] else "no speed data"
            mention   = (s["raw_mention"] or "")[:100]
            rprint(f"  [{s['sentiment'] or 'unknown'}] {speed_str} — {mention}")


@cli.command()
@click.option("--city",      default=None, help="Filter by city name")
@click.option("--min-speed", default=None, type=float, help="Minimum avg speed in Mbps")
@click.option("--min-score", default=None, type=int,   help="Minimum WiFi score (0–100)")
@click.option("--tag",       default=None, help="Filter by tag: remote-work, hiker-friendly, budget, etc.")
def results(city, min_speed, min_score, tag):
    """Query scraped hotels from the local database."""
    conn = get_db()
    rows = conn.execute("""
        SELECT h.name, h.city, h.address, h.price_level,
               s.wifi_score, s.avg_speed_mbps, s.wifi_sentiment,
               s.use_case_tags, s.signal_count
        FROM hotels h
        JOIN hotel_wifi_summary s ON s.hotel_id = h.id
        ORDER BY s.wifi_score DESC
    """).fetchall()
    conn.close()

    filtered = []
    for r in rows:
        if city      and city.lower() not in (r["city"] or "").lower():             continue
        if min_speed and (not r["avg_speed_mbps"] or r["avg_speed_mbps"] < min_speed): continue
        if min_score and (not r["wifi_score"]     or r["wifi_score"]     < min_score): continue
        if tag:
            tags = json.loads(r["use_case_tags"] or "[]")
            if tag not in tags: continue
        filtered.append(r)

    if not filtered:
        rprint("[yellow]No results match those filters.[/]")
        return

    table = Table(title="Signal — Hotel WiFi Results", show_lines=True)
    table.add_column("Hotel",     style="bold", max_width=30)
    table.add_column("City")
    table.add_column("Score",     justify="center")
    table.add_column("Avg Speed", justify="right")
    table.add_column("Sentiment")
    table.add_column("Tags", max_width=35)

    for r in filtered:
        score  = r["wifi_score"] or 0
        color  = "green" if score >= 70 else "yellow" if score >= 40 else "red"
        speed  = f"{r['avg_speed_mbps']} Mbps" if r["avg_speed_mbps"] else "—"
        tags   = ", ".join(json.loads(r["use_case_tags"] or "[]"))
        table.add_row(
            r["name"],
            r["city"] or "—",
            f"[{color}]{score}[/]",
            speed,
            r["wifi_sentiment"] or "—",
            tags or "—"
        )

    console.print(table)


@cli.command()
@click.argument("output_file")
def export(output_file):
    """Export all results to JSON. Use path ../web/src/data/hotels.json to feed the web app."""
    conn = get_db()
    rows = conn.execute("""
        SELECT h.name, h.address, h.city, h.lat, h.lng,
               h.google_rating, h.price_level,
               s.wifi_score, s.avg_speed_mbps, s.min_speed_mbps, s.max_speed_mbps,
               s.wifi_sentiment, s.sentiment_score, s.signal_count, s.use_case_tags,
               h.id
        FROM hotels h
        JOIN hotel_wifi_summary s ON s.hotel_id = h.id
        ORDER BY s.wifi_score DESC
    """).fetchall()
    conn.close()

    output = []
    for r in rows:
        output.append({
            "id":           r["id"],
            "name":         r["name"],
            "address":      r["address"],
            "city":         r["city"],
            "coordinates":  {"lat": r["lat"], "lng": r["lng"]},
            "google_rating":r["google_rating"],
            "price_level":  r["price_level"],
            "wifi": {
                "score":           r["wifi_score"],
                "avg_speed_mbps":  r["avg_speed_mbps"],
                "min_speed_mbps":  r["min_speed_mbps"],
                "max_speed_mbps":  r["max_speed_mbps"],
                "sentiment":       r["wifi_sentiment"],
                "sentiment_score": r["sentiment_score"],
                "signal_count":    r["signal_count"],
                "use_case_tags":   json.loads(r["use_case_tags"] or "[]")
            }
        })

    Path(output_file).parent.mkdir(parents=True, exist_ok=True)
    Path(output_file).write_text(json.dumps(output, indent=2))
    rprint(f"[green]✓[/] Exported {len(output)} hotels → {output_file}")


if __name__ == "__main__":
    cli()
