'use client'
import { useState, useEffect, useCallback } from 'react'
import type { Hotel } from '@/types'
import HotelCard from '@/components/HotelCard'
import Map from '@/components/Map'

const FILTERS = [
  { label: 'All',            key: 'all' },
  { label: 'Remote work',    key: 'remote-work' },
  { label: 'Hiker-friendly', key: 'hiker-friendly' },
  { label: 'Budget',         key: 'budget' },
  { label: '100+ Mbps',      key: '100plus' },
  { label: 'Gigabit',        key: 'gigabit-tier' },
]

const SORT_OPTIONS = [
  { label: 'Best WiFi score', value: 'score' },
  { label: 'Fastest speed',   value: 'speed' },
  { label: 'Highest rated',   value: 'rating' },
  { label: 'Price: low–high', value: 'price' },
]

interface Stats {
  count:    number
  avgSpeed: number | null
  topHotel: Hotel | null
}

export default function Home() {
  const [draftQuery, setDraft] = useState('')
  const [query,      setQuery] = useState('')
  const [activeTag,  setTag]   = useState('all')
  const [sort,       setSort]  = useState('score')
  const [hotels,   setHotels]  = useState<Hotel[]>([])
  const [stats,     setStats]  = useState<Stats>({ count: 0, avgSpeed: null, topHotel: null })
  const [loading, setLoading]  = useState(true)

  const loadHotels = useCallback(async () => {
    setLoading(true)
    const params = new URLSearchParams({ sort })
    if (query)                                        params.set('q',        query)
    if (activeTag !== 'all' && activeTag !== '100plus') params.set('tag',      activeTag)
    if (activeTag === '100plus')                       params.set('minSpeed', '100')

    const res  = await window.fetch('/api/hotels?' + params.toString())
    const data = await res.json()
    setHotels(data.hotels)
    setStats(data.stats)
    setLoading(false)
  }, [query, activeTag, sort])

  useEffect(() => { loadHotels() }, [loadHotels])

  function handleSearch(e: React.FormEvent) {
    e.preventDefault()
    setQuery(draftQuery)
  }

  return (
    <div className="min-h-screen bg-[#f9f8f5]">

      {/* Header */}
      <header className="bg-white border-b border-stone-200 sticky top-0 z-10">
        <div className="max-w-3xl mx-auto px-5 h-14 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-7 h-7 rounded-md bg-emerald-500 flex items-center justify-center">
              <svg className="w-4 h-4 text-white" fill="none" stroke="currentColor" strokeWidth={2.5} viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" d="M8.288 15.038a5.25 5.25 0 017.424 0M5.106 11.856c3.807-3.808 9.98-3.808 13.788 0M1.924 8.674c5.565-5.565 14.587-5.565 20.152 0M12.53 18.22l-.53.53-.53-.53a.75.75 0 011.06 0z"/>
              </svg>
            </div>
            <span className="font-semibold text-stone-900 tracking-tight">signal</span>
            <span className="text-[11px] text-stone-400 border border-stone-200 rounded px-1.5 py-0.5 leading-none">beta</span>
          </div>
          <p className="text-xs text-stone-400 hidden sm:block">hotels with actually good wifi</p>
        </div>
      </header>

      <main className="max-w-3xl mx-auto px-5 py-6 space-y-5">

        {/* Search */}
        <form onSubmit={handleSearch} className="flex gap-2">
          <div className="relative flex-1">
            <svg className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-stone-400" fill="none" stroke="currentColor" strokeWidth={2} viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-5.197-5.197m0 0A7.5 7.5 0 105.196 5.196a7.5 7.5 0 0010.607 10.607z"/>
            </svg>
            <input
              type="text"
              value={draftQuery}
              onChange={e => setDraft(e.target.value)}
              placeholder="City, neighborhood, or hotel name..."
              className="w-full h-10 pl-9 pr-4 bg-white border border-stone-200 rounded-lg text-sm text-stone-900 placeholder-stone-400 focus:outline-none focus:border-stone-400 transition-colors"
            />
          </div>
          <button
            type="submit"
            className="h-10 px-5 bg-stone-900 text-white text-sm font-medium rounded-lg hover:bg-stone-800 active:scale-[0.98] transition-all"
          >
            Search
          </button>
        </form>

        {/* Filters */}
        <div className="flex flex-wrap gap-2">
          {FILTERS.map(f => (
            <button
              key={f.key}
              onClick={() => setTag(f.key)}
              className={`h-8 px-3.5 rounded-full text-xs font-medium border transition-colors ${
                activeTag === f.key
                  ? 'bg-stone-900 text-white border-stone-900'
                  : 'bg-white text-stone-600 border-stone-200 hover:border-stone-400'
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>

        {/* Map */}
        <Map hotels={hotels} mapboxToken={process.env.NEXT_PUBLIC_MAPBOX_TOKEN} />

        {/* Stats */}
        <div className="grid grid-cols-3 gap-3">
          {[
            { label: 'Hotels found', value: String(stats.count),                                              sub: 'in results' },
            { label: 'Avg download',  value: stats.avgSpeed ? stats.avgSpeed + ' Mbps' : '—',                  sub: 'across results' },
            { label: 'Top pick',      value: stats.topHotel?.name ?? '—', sub: stats.topHotel ? 'Score ' + stats.topHotel.wifi.score + '/100' : '' },
          ].map(s => (
            <div key={s.label} className="bg-white border border-stone-200 rounded-xl px-4 py-3">
              <p className="text-[11px] text-stone-400 mb-1">{s.label}</p>
              <p className="text-base font-semibold text-stone-900 truncate">{s.value}</p>
              <p className="text-[11px] text-stone-400 mt-0.5">{s.sub}</p>
            </div>
          ))}
        </div>

        {/* Results header */}
        <div className="flex items-center justify-between">
          <p className="text-sm text-stone-500">
            {loading
              ? 'Searching...'
              : stats.count + ' result' + (stats.count !== 1 ? 's' : '')}
          </p>
          <select
            value={sort}
            onChange={e => setSort(e.target.value)}
            className="text-xs border border-stone-200 rounded-lg px-2.5 py-1.5 bg-white text-stone-700 focus:outline-none focus:border-stone-400 cursor-pointer"
          >
            {SORT_OPTIONS.map(o => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </select>
        </div>

        {/* Hotel list */}
        <div className="space-y-3">
          {loading ? (
            Array.from({ length: 4 }).map((_, i) => (
              <div key={i} className="h-28 bg-white border border-stone-200 rounded-xl animate-pulse" />
            ))
          ) : hotels.length === 0 ? (
            <div className="bg-white border border-stone-200 rounded-xl py-14 text-center">
              <p className="text-stone-400 text-sm">No hotels match those filters.</p>
            </div>
          ) : (
            hotels.map((hotel, i) => (
              <HotelCard key={hotel.id} hotel={hotel} rank={i + 1} />
            ))
          )}
        </div>

        {/* Footer */}
        <footer className="text-center pt-4 pb-8">
          <p className="text-xs text-stone-400">
            WiFi signals extracted from Google, TripAdvisor, and Booking.com reviews using Claude.{' '}
            <a href="#" className="underline underline-offset-2 hover:text-stone-600 transition-colors">
              Contribute data ↗
            </a>
          </p>
        </footer>

      </main>
    </div>
  )
}
