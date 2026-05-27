export interface WifiData {
  score: number
  avg_speed_mbps: number | null
  min_speed_mbps: number | null
  max_speed_mbps: number | null
  sentiment: 'excellent' | 'good' | 'acceptable' | 'poor' | 'terrible' | null
  sentiment_score: number | null
  signal_count: number
  use_case_tags: string[]
}

export interface Hotel {
  id: string
  name: string
  address: string
  city: string
  coordinates: { lat: number; lng: number }
  google_rating: number | null
  price_level: number | null
  wifi: WifiData
}

export interface SearchParams {
  q?: string
  city?: string
  tag?: string
  minSpeed?: number
  minScore?: number
  sort?: 'score' | 'speed' | 'price' | 'rating'
}
