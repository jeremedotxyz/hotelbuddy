import type { Metadata } from 'next'
import './globals.css'

export const metadata: Metadata = {
  title: 'Signal — Hotels with Actually Good WiFi',
  description: 'Find hotels with verified fast internet, ranked by real guest speed tests and reviews.',
  openGraph: {
    title: 'Signal — Hotels with Actually Good WiFi',
    description: 'WiFi quality aggregated from real guest reviews using AI.',
    type: 'website',
  },
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  )
}
