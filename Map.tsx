'use client'
import { useEffect, useRef } from 'react'
import type { Hotel } from '@/types'

interface Props {
  hotels: Hotel[]
  mapboxToken?: string
}

// Drop your Mapbox token into NEXT_PUBLIC_MAPBOX_TOKEN and the map activates.
// Without a token, a clean placeholder renders instead — everything else works fine.
export default function Map({ hotels, mapboxToken }: Props) {
  const containerRef = useRef<HTMLDivElement>(null)
  const mapRef       = useRef<unknown>(null)

  useEffect(() => {
    if (!mapboxToken || !containerRef.current || mapRef.current) return

    import('mapbox-gl').then(({ default: mapboxgl }) => {
      // Also import the CSS
      import('mapbox-gl/dist/mapbox-gl.css')

      mapboxgl.accessToken = mapboxToken
      const map = new mapboxgl.Map({
        container: containerRef.current!,
        style:  'mapbox://styles/mapbox/light-v11',
        center: [-122.68, 45.52],
        zoom:   11,
      })
      mapRef.current = map

      map.on('load', () => {
        hotels.forEach(hotel => {
          if (!hotel.coordinates?.lat) return
          const score = hotel.wifi.score
          const color = score >= 70 ? '#10b981' : score >= 40 ? '#f59e0b' : '#ef4444'

          const el = document.createElement('div')
          el.style.cssText = `
            width:32px;height:32px;border-radius:50%;
            background:${color};border:2.5px solid white;
            box-shadow:0 2px 8px rgba(0,0,0,.2);
            display:flex;align-items:center;justify-content:center;
            font-size:10px;font-weight:600;color:white;cursor:pointer;
            font-family:system-ui,sans-serif;
          `
          el.textContent = String(score)

          new mapboxgl.Marker(el)
            .setLngLat([hotel.coordinates.lng, hotel.coordinates.lat])
            .setPopup(
              new mapboxgl.Popup({ offset: 20 }).setHTML(
                `<strong>${hotel.name}</strong><br/>
                 ${hotel.wifi.avg_speed_mbps ?? '?'} Mbps avg · Score ${score}/100`
              )
            )
            .addTo(map)
        })
      })
    })
  }, [hotels, mapboxToken])

  if (!mapboxToken) {
    return (
      <div className="w-full h-[200px] bg-stone-50 border border-stone-200 rounded-xl flex flex-col items-center justify-center gap-2">
        <svg className="w-7 h-7 text-stone-300" fill="none" stroke="currentColor" strokeWidth={1.5} viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" d="M9 6.75V15m6-6v8.25m.503 3.498l4.875-2.437c.381-.19.622-.58.622-1.006V4.82c0-.836-.88-1.38-1.628-1.006l-3.869 1.934c-.317.159-.69.159-1.006 0L9.503 3.252a1.125 1.125 0 00-1.006 0L3.622 5.689C3.24 5.88 3 6.27 3 6.695V19.18c0 .836.88 1.38 1.628 1.006l3.869-1.934c.317-.159.69-.159 1.006 0l4.994 2.497c.317.158.69.158 1.006 0z"/>
        </svg>
        <p className="text-sm font-medium text-stone-400">Map view</p>
        <p className="text-xs text-stone-300">
          Set <code className="bg-stone-100 text-stone-500 px-1 rounded">NEXT_PUBLIC_MAPBOX_TOKEN</code> to enable
        </p>
      </div>
    )
  }

  return (
    <div
      ref={containerRef}
      className="w-full h-[200px] rounded-xl overflow-hidden border border-stone-200"
    />
  )
}
