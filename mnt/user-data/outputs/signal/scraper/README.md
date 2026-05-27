# signal / scraper

Python pipeline that fetches hotel reviews from Google Places, extracts WiFi quality signals using Claude, and stores structured results in SQLite.

## Setup

```bash
pip install -r requirements.txt

export GOOGLE_PLACES_API_KEY="your_key"
export ANTHROPIC_API_KEY="your_key"
```

## Commands

```bash
# Find hotels + their Place IDs
python scraper.py search "Portland OR hotels"
python scraper.py search "Cascade Locks OR" --limit 5

# Scrape a hotel by Place ID
python scraper.py scrape --place-id ChIJXXXXXXXXXXXX

# Query local results
python scraper.py results
python scraper.py results --city "Portland" --min-speed 100 --tag remote-work
python scraper.py results --min-score 70

# Export to JSON for the web app
python scraper.py export ../web/src/data/hotels.json
```

## Tests

```bash
python test_scraper.py
# 17 tests — no API keys needed
```

## Output schema

```json
{
  "name": "Ace Hotel Portland",
  "city": "Portland",
  "coordinates": { "lat": 45.523, "lng": -122.682 },
  "wifi": {
    "score": 98,
    "avg_speed_mbps": 512,
    "sentiment": "excellent",
    "use_case_tags": ["gigabit-tier", "remote-work", "reliable"],
    "signal_count": 12
  }
}
```

See [SETUP.md](../SETUP.md) for the full walkthrough including Outscraper integration for 100+ reviews per hotel.
