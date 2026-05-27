import { NextRequest, NextResponse } from 'next/server'
import { searchHotels, getStats } from '@/lib/hotels'
import type { SearchParams } from '@/types'

export async function GET(req: NextRequest) {
  const sp = req.nextUrl.searchParams

  const params: SearchParams = {
    q:        sp.get('q')        ?? undefined,
    city:     sp.get('city')     ?? undefined,
    tag:      sp.get('tag')      ?? undefined,
    sort:     (sp.get('sort') as SearchParams['sort']) ?? 'score',
    minSpeed: sp.has('minSpeed') ? Number(sp.get('minSpeed')) : undefined,
    minScore: sp.has('minScore') ? Number(sp.get('minScore')) : undefined,
  }

  const hotels = searchHotels(params)
  const stats  = getStats(hotels)

  return NextResponse.json({ hotels, stats })
}
