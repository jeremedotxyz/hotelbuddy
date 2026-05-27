# Setup Guide

Everything you need to go from zero to a running Signal instance.

---

## Prerequisites

| Tool | Version | Notes |
|------|---------|-------|
| Python | 3.10+ | `python3 --version` |
| Node.js | 18+ | `node --version` |
| npm | 9+ | comes with Node |
| Git | any | `git --version` |

---

## 1. API Keys

You need two keys to run the full pipeline. The web app works without them using seed data.

### Google Places API

1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Create a project (or use an existing one)
3. Navigate to **APIs & Services → Library**
4. Search for **Places API** and enable it
5. Go to **APIs & Services → Credentials → Create Credentials → API Key**
6. Copy the key — this is your `GOOGLE_PLACES_API_KEY`

> **Cost:** Google gives $200/month free credit. Each Place Details call costs ~$0.017. That's ~11,700 free hotel scrapes per month.

### Anthropic API

1. Go to [console.anthropic.com](https://console.anthropic.com)
2. **API Keys → Create Key**
3. Copy it — this is your `ANTHROPIC_API_KEY`

> **Cost:** `claude-sonnet-4-5` costs ~$3/MTok input, $15/MTok output. Extracting WiFi signals from 5 reviews per hotel costs roughly $0.001–0.003 per hotel.

### Mapbox (optional — for map view)

1. Go to [account.mapbox.com](https://account.mapbox.com)
2. **Tokens → Create a token**
3. Copy it — this is your `NEXT_PUBLIC_MAPBOX_TOKEN`

> The map renders a placeholder without this token. Everything else works fine.

---

## 2. Scraper Setup

```bash
cd scraper
pip install -r requirements.txt
```

Set your keys (add to `~/.zshrc` or `~/.bashrc` to persist):

```bash
export GOOGLE_PLACES_API_KEY="your_key_here"
export ANTHROPIC_API_KEY="your_key_here"
```

Verify setup by running the tests (no keys needed):

```bash
python test_scraper.py
# Expected: 17 tests, 0 failures
```

---

## 3. Running the Scraper

### Search for hotels

```bash
python scraper.py search "Portland OR hotels"
python scraper.py search "Seattle WA downtown hotels" --limit 15
python scraper.py search "Cascade Locks OR"   # PCT trail towns
```

This returns a table with hotel names and Place IDs. Copy the Place ID for hotels you want to scrape.

### Scrape a hotel

```bash
python scraper.py scrape --place-id ChIJXXXXXXXXXXXX
```

This will:
- Fetch place details and up to 5 reviews from Google Places
- Run Claude extraction on each review
- Store WiFi signals and a composite score to `hotel_wifi.db`
- Print a summary with score, avg speed, sentiment, and use case tags

### Query your database

```bash
# All results, sorted by WiFi score
python scraper.py results

# Filter by city
python scraper.py results --city "Portland"

# Remote work ready, 100+ Mbps
python scraper.py results --min-speed 100 --tag remote-work

# High confidence results only
python scraper.py results --min-score 70
```

### Export for the web app

```bash
# Export to the web app's data directory
python scraper.py export ../web/src/data/hotels.json

# Or export anywhere
python scraper.py export ~/Desktop/hotels.json
```

---

## 4. Web App Setup

```bash
cd web
npm install
```

Copy the env template:

```bash
cp .env.example .env.local
```

Edit `.env.local` and add your keys:

```
NEXT_PUBLIC_MAPBOX_TOKEN=your_mapbox_token_here
```

> The Google Places key is only used by the scraper, not the web app.

Start the dev server:

```bash
npm run dev
# Opens at http://localhost:3000
```

### Build for production

```bash
npm run build
npm start
```

---

## 5. The Full Loop

```bash
# Terminal 1 — scrape a city
cd scraper
python scraper.py search "Portland OR hotels" --limit 20

# Scrape the top 10 results (get Place IDs from search output)
python scraper.py scrape --place-id ChIJabc...
python scraper.py scrape --place-id ChIJdef...
# ... repeat for each hotel

# Export to web app
python scraper.py export ../web/src/data/hotels.json

# Terminal 2 — web app picks up new data on next request
cd web && npm run dev
```

---

## 6. Getting More Than 5 Reviews

Google Places free tier caps at 5 reviews per hotel. Two easy paths to more:

### Option A — Outscraper

```bash
pip install outscraper
```

Replace the `place_details()` call in `scraper.py`:

```python
from outscraper import ApiClient

client = ApiClient(api_key=os.environ["OUTSCRAPER_API_KEY"])

def place_details_outscraper(place_id: str) -> dict:
    results = client.google_maps_reviews([place_id], reviews_limit=100, language="en")
    # Map to the same shape as the Google Places response
    return results[0]
```

Outscraper costs ~$0.001/review. 100 reviews × 50 hotels = $5.

### Option B — Apify TripAdvisor Actor

Use the Apify TripAdvisor Reviews Scraper. Export results as JSON and point `scraper.py` at the file:

```python
def load_apify_reviews(filepath: str) -> list[dict]:
    with open(filepath) as f:
        return json.load(f)
```

---

## 7. Deployment (Netlify)

1. Push your repo to GitHub
2. Go to [app.netlify.com](https://app.netlify.com) → **Add new site → Import from Git**
3. Select your repo
4. Build settings (auto-detected):
   - **Build command:** `npm run build`
   - **Publish directory:** `.next`
5. **Site Settings → Environment Variables** — add `NEXT_PUBLIC_MAPBOX_TOKEN`
6. Deploy

The `data/hotels.json` file is bundled at build time. Re-deploy after running a scraper export to update the dataset.

---

## Troubleshooting

**`GOOGLE_PLACES_API_KEY not set`**  
The env var isn't exported. Run `export GOOGLE_PLACES_API_KEY=your_key` or add it to your shell profile.

**`Places API error: REQUEST_DENIED`**  
The key is set but Places API isn't enabled in your Google Cloud project. Go to APIs & Services → Library → enable Places API.

**`ANTHROPIC_API_KEY not set`**  
Same as above — export it or add to shell profile.

**`npm run build` fails with TypeScript errors**  
Run `npx tsc --noEmit` to see the specific errors. Most common cause is a mismatched Next.js version — this project targets Next.js 15.

**Map shows placeholder despite token being set**  
Make sure the token is in `.env.local` (not `.env`) and prefixed with `NEXT_PUBLIC_`. Restart the dev server after adding it.
