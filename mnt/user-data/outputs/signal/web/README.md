# signal / web

Next.js 15 frontend for the Signal hotel WiFi aggregator.

## Setup

```bash
npm install
cp .env.example .env.local
# add NEXT_PUBLIC_MAPBOX_TOKEN to .env.local (optional — map placeholder shows without it)
npm run dev   # http://localhost:3000
```

## Data

The app reads from `src/data/hotels.json`. To update with fresh scraper data:

```bash
cd ../scraper
python scraper.py export ../web/src/data/hotels.json
```

Then restart the dev server (or redeploy — data is bundled at build time).

## API routes

```
GET /api/hotels
  ?q=portland          text search (name, city, address)
  ?tag=remote-work     use case tag filter
  ?minSpeed=100        minimum avg Mbps
  ?minScore=70         minimum WiFi score
  ?sort=score|speed|rating|price

GET /api/hotels/:id    single hotel detail
```

## Env vars

| Variable | Required | Description |
|----------|----------|-------------|
| `NEXT_PUBLIC_MAPBOX_TOKEN` | No | Enables interactive map. Get one free at account.mapbox.com |

## Deploy

```bash
npm run build   # verify clean build
```

Then connect to Netlify. Build command: `npm run build`. Publish directory: `.next`.
Add `NEXT_PUBLIC_MAPBOX_TOKEN` under Site Settings → Environment Variables.
