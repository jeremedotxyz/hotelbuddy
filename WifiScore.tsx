'use client'
import type { WifiData } from '@/types'

function sentimentColor(sentiment: WifiData['sentiment']): string {
  switch (sentiment) {
    case 'excellent': return 'text-emerald-700 bg-emerald-50 border-emerald-200'
    case 'good':      return 'text-emerald-600 bg-emerald-50 border-emerald-200'
    case 'acceptable':return 'text-amber-700 bg-amber-50 border-amber-200'
    case 'poor':
    case 'terrible':  return 'text-red-700 bg-red-50 border-red-200'
    default:          return 'text-stone-500 bg-stone-50 border-stone-200'
  }
}

function barColor(sentiment: WifiData['sentiment']): string {
  if (sentiment === 'excellent' || sentiment === 'good') return 'bg-emerald-500'
  if (sentiment === 'acceptable') return 'bg-amber-500'
  if (sentiment === 'poor' || sentiment === 'terrible')  return 'bg-red-500'
  return 'bg-stone-400'
}

function filledBars(speed: number | null): number {
  if (!speed)       return 1
  if (speed >= 400) return 4
  if (speed >= 150) return 3
  if (speed >= 75)  return 2
  return 1
}

interface Props {
  wifi: WifiData
  size?: 'sm' | 'lg'
}

export default function WifiScore({ wifi, size = 'sm' }: Props) {
  const filled  = filledBars(wifi.avg_speed_mbps)
  const barCls  = barColor(wifi.sentiment)
  const heights = size === 'lg' ? [10, 15, 21, 28] : [7, 10, 14, 18]

  return (
    <div className={`flex flex-col items-end gap-1 ${size === 'lg' ? 'min-w-[80px]' : 'min-w-[60px]'}`}>
      <div className="flex items-end gap-[3px]">
        {heights.map((h, i) => (
          <div
            key={i}
            className={`w-[5px] rounded-sm transition-colors ${i < filled ? barCls : 'bg-stone-200'}`}
            style={{ height: h }}
          />
        ))}
      </div>

      {wifi.avg_speed_mbps ? (
        <div className="text-right">
          <span className={`font-semibold tabular-nums ${size === 'lg' ? 'text-2xl' : 'text-lg'} text-stone-900`}>
            {Math.round(wifi.avg_speed_mbps)}
          </span>
          <span className="text-xs text-stone-400 ml-0.5">Mbps</span>
        </div>
      ) : (
        <span className="text-xs text-stone-400">no data</span>
      )}

      {wifi.sentiment && (
        <span className={`text-[10px] font-medium px-1.5 py-0.5 rounded border capitalize ${sentimentColor(wifi.sentiment)}`}>
          {wifi.sentiment}
        </span>
      )}
    </div>
  )
}
