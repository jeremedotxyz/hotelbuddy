import type { Hotel, SearchParams } from '@/types'

// Data source: JSON exported from the Python scraper via:
//   python scraper.py export ../web/src/data/hotels.json
//
// To swap for a live DB (e.g. better-sqlite3 or Postgres), replace this
// import with a DB query — the API shape stays the same.
import rawData from '@/data/hotels.json'

const hotels = rawData as Hotel[]

export function searchHotels(params: SearchParams): Hotel[] {
  let results = [...hotels]

  if (params.q) {
    const q = params.q.toLowerCase()
    results = results.filter(h =>
      h.name.toLowerCase().includes(q) ||
      h.city.toLowerCase().includes(q) ||
      h.address.toLowerCase().includes(q)
    )
  }

  if (params.city) {
    const city = params.city.toLowerCase()
    results = results.filter(h => h.city.toLowerCase().includes(city))
  }

  if (params.tag) {
    results = results.filter(h => h.wifi.use_case_tags.includes(params.tag!))
  }

  if (params.minSpeed) {
    results = results.filter(h =>
      h.wifi.avg_speed_mbps !== null && h.wifi.avg_speed_mbps >= params.minSpeed!
    )
  }

  if (params.minScore) {
    results = results.filter(h => h.wifi.score >= params.minScore!)
  }

  switch (params.sort) {
    case 'speed':
      results.sort((a, b) => (b.wifi.avg_speed_mbps ?? 0) - (a.wifi.avg_speed_mbps ?? 0))
      break
    case 'price':
      results.sort((a, b) => (a.price_level ?? 9) - (b.price_level ?? 9))
      break
    case 'rating':
      results.sort((a, b) => (b.google_rating ?? 0) - (a.google_rating ?? 0))
      break
    case 'score':
    default:
      results.sort((a, b) => b.wifi.score - a.wifi.score)
  }

  return results
}

export function getHotel(id: string): Hotel | undefined {
  return hotels.find(h => h.id === id)
}

export function getStats(hotelList: Hotel[]) {
  const speeds   = hotelList.map(h => h.wifi.avg_speed_mbps).filter(Boolean) as number[]
  const avgSpeed = speeds.length
    ? Math.round(speeds.reduce((a, b) => a + b, 0) / speeds.length)
    : null
  return {
    count:    hotelList.length,
    avgSpeed,
    topHotel: hotelList[0] ?? null,
  }
}
