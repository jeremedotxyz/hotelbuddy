# signal

> Hotels with actually good WiFi.

Signal aggregates hotel WiFi quality from real guest reviews, extracts speed data and sentiment using Claude, and surfaces results through a searchable web app. Built for remote workers, digital nomads, and long-distance hikers who need to know if the internet actually works before booking.

---

## What it does

1. **Scraper** — queries Google Places for hotels, pulls reviews, runs Claude extraction to find speed mentions, sentiment, and reliability signals
2. **Web app** — Next.js frontend with search, filters (remote work, hiker-friendly, budget, speed thresholds), map view, and WiFi score rankings

---

## Project structure

```
signal/
├── README.md               ← you are here
├── SETUP.md                ← full setup walkthrough
├── .gitignore
│
├── scraper/                ← Python pipeline
│   ├── README.md
│   ├── scraper.py          ← CLI: search, scrape, results, export
│   ├── test_scraper.py     ← 17 tests, no API keys needed
│   └── requirements.txt
│
└── web/                    ← Next.js app
    ├── README.md
    ├── package.json
    ├── next.config.mjs
    ├── tsconfig.json
    ├── tailwind.config.ts
    ├── .env.example
    └── src/
        ├── app/
        │   ├── layout.tsx
        │   ├── page.tsx            ← main search UI
        │   ├── globals.css
        │   └── api/
        │       └── hotels/
        │           ├── route.ts        ← GET /api/hotels
        │           └── [id]/
        │               └── route.ts    ← GET /api/hotels/:id
        ├── components/
        │   ├── HotelCard.tsx
        │   ├── WifiScore.tsx
        │   └── Map.tsx
        ├── lib/
        │   └── hotels.ts       ← data access layer
        ├── types/
        │   └── index.ts
        └── data/
            └── hotels.json     ← seed data (scraper output shape)
```

---

## Quick start

See **[SETUP.md](./SETUP.md)** for the full walkthrough.

```bash
# 1. Clone
git clone https://github.com/yourname/signal.git && cd signal

# 2. Run the scraper
cd scraper
pip install -r requirements.txt
export GOOGLE_PLACES_API_KEY=your_key
export ANTHROPIC_API_KEY=your_key
python scraper.py search "Portland OR hotels"
python scraper.py scrape --place-id ChIJXXXXX
python scraper.py export ../web/src/data/hotels.json

# 3. Run the web app
cd ../web
npm install
npm run dev   # http://localhost:3000
```

---

## Data flow

```
Google Places API
    └── hotel details + reviews (5/hotel free tier; Outscraper for more)
            └── Claude (claude-sonnet-4-5)
                    ├── speed_mbps extraction
                    ├── speed_confidence (measured / estimated / inferred)
                    ├── sentiment scoring (-1.0 → 1.0)
                    └── raw_mention (exact quote)
                            └── SQLite (hotel_wifi.db)
                                    └── JSON export
                                            └── Next.js web app
                                                    ├── /api/hotels (search + filter)
                                                    └── /api/hotels/:id (detail)
```

---

## WiFi score

Composite 0–100 score per hotel:

| Component | Weight | Notes |
|-----------|--------|-------|
| Speed score | up to 50 pts | 600 Mbps = max |
| Sentiment score | up to 40 pts | mapped from -1→1 range |
| Signal confidence | up to 10 pts | volume of WiFi mentions |

---

## Use case tags

| Tag | Meaning |
|-----|---------|
| `gigabit-tier` | 300+ Mbps avg |
| `remote-work` | 100+ Mbps, consistent |
| `reliable` | excellent/good sentiment |
| `hiker-friendly` | hostel/motel/inn, gear-friendly |
| `budget` | price level 1–2 |
| `avoid-for-work` | poor/terrible sentiment |

---

## Scaling beyond 5 reviews

Google Places Free tier returns 5 reviews per hotel. Options to get more:

- **[Outscraper](https://outscraper.com)** — paid, returns 100+ Google Maps reviews, drop-in replacement for `place_details()` in `scraper.py`
- **[Apify](https://apify.com)** — TripAdvisor + Booking.com actors, reliable and cheap
- **Crowdsourced** — add a speed test submission form to the web app; users contribute measurements directly

---

## Deployment

The web app deploys to Netlify with zero config:

```bash
cd web && npm run build   # verify clean build first
```

Then connect your GitHub repo in the Netlify dashboard. Set env vars under Site Settings → Environment Variables.

---

## Roadmap

- [ ] Outscraper integration (100+ reviews per hotel)
- [ ] User-submitted speed tests
- [ ] Mapbox map with score pins
- [ ] Hotel detail page (`/hotels/[id]`)
- [ ] PCT trail towns preset filter
- [ ] Email digest: "best WiFi in [city] this week"
- [ ] Verified badge for hotels that provide official speed data

---

## Stack

| Layer | Tech |
|-------|------|
| Scraper | Python 3.12, httpx, anthropic, rich, click, sqlite3 |
| Web | Next.js 15, TypeScript, Tailwind CSS |
| Map | Mapbox GL JS |
| Data | SQLite (scraper) → JSON export → Next.js |
| Deploy | Netlify |

---

## License

MIT
