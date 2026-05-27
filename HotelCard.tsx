'use client'
import type { Hotel } from '@/types'
import WifiScore from './WifiScore'

const TAG_STYLES: Record<string, string> = {
  'gigabit-tier':      'bg-violet-50 text-violet-700 border-violet-200',
  'remote-work':       'bg-sky-50 text-sky-700 border-sky-200',
  'reliable':          'bg-emerald-50 text-emerald-700 border-emerald-200',
  'hiker-friendly':    'bg-amber-50 text-amber-700 border-amber-200',
  'budget':            'bg-stone-50 text-stone-600 border-stone-200',
  'avoid-for-work':    'bg-red-50 text-red-700 border-red-200',
  'limited-bandwidth': 'bg-orange-50 text-orange-700 border-orange-200',
}

const PRICE_LABEL: Record<number, string> = { 1: '$', 2: '$$', 3: '$$$', 4: '$$$$' }

interface Props {
  hotel: Hotel
  rank?: number
}

export default function HotelCard({ hotel, rank }: Props) {
  return (
    <article className="group flex items-start gap-4 bg-white border border-stone-200 rounded-xl px-5 py-4 hover:border-stone-400 hover:shadow-sm transition-all duration-150">

      {rank !== undefined && (
        <div className="shrink-0 w-5 text-center text-xs font-medium text-stone-400 pt-0.5">
          {rank}
        </div>
      )}

      <div className="flex-1 min-w-0">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <h3 className="font-semibold text-stone-900 text-[15px] leading-snug truncate">
              {hotel.name}
            </h3>
            <p className="text-xs text-stone-400 mt-0.5 flex items-center gap-1">
              <svg className="w-3 h-3 shrink-0" fill="none" stroke="currentColor" strokeWidth={2} viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" d="M17.657 16.657L13.414 20.9a2 2 0 01-2.828 0l-4.243-4.243a8 8 0 1111.314 0z"/>
                <path strokeLinecap="round" strokeLinejoin="round" d="M15 11a3 3 0 11-6 0 3 3 0 016 0z"/>
              </svg>
              <span className="truncate">{hotel.address}</span>
            </p>
          </div>
          <WifiScore wifi={hotel.wifi} />
        </div>

        <div className="flex flex-wrap gap-1.5 mt-3">
          {hotel.wifi.use_case_tags.map(tag => (
            <span
              key={tag}
              className={`text-[11px] font-medium px-2 py-0.5 rounded-md border ${TAG_STYLES[tag] ?? 'bg-stone-50 text-stone-500 border-stone-200'}`}
            >
              {tag.replace(/-/g, ' ')}
            </span>
          ))}
        </div>

        <div className="flex items-center gap-3 mt-2.5 text-xs text-stone-400">
          {hotel.google_rating && (
            <span className="flex items-center gap-1">
              <svg className="w-3 h-3 text-amber-400 fill-amber-400" viewBox="0 0 24 24">
                <path d="M12 2l3.09 6.26L22 9.27l-5 4.87 1.18 6.88L12 17.77l-6.18 3.25L7 14.14 2 9.27l6.91-1.01L12 2z"/>
              </svg>
              {hotel.google_rating.toFixed(1)}
            </span>
          )}
          {hotel.price_level && <span>{PRICE_LABEL[hotel.price_level] ?? '—'}</span>}
          <span>{hotel.wifi.signal_count} review{hotel.wifi.signal_count !== 1 ? 's' : ''} analyzed</span>
          <span className="ml-auto font-medium text-stone-500">Score {hotel.wifi.score}/100</span>
        </div>
      </div>
    </article>
  )
}
