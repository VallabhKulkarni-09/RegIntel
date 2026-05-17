import type { Metadata } from 'next'
import './globals.css'
import Navbar from '@/components/layout/Navbar'

export const metadata: Metadata = {
  title: 'RegIntel — Regulatory Document Intelligence',
  description:
    'Pharmaceutical regulatory document intelligence powered by PageIndex. Upload drug submission PDFs, build hierarchical indexes, and perform multi-hop Q&A.',
}

import { Inter } from 'next/font/google'

const inter = Inter({ subsets: ['latin'] })

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en">
      <body className={`min-h-screen bg-[var(--bg-primary)] text-[var(--text-primary)] antialiased selection:bg-[var(--accent-blue)]/30 ${inter.className}`} suppressHydrationWarning>
        <Navbar />
        <main className="pt-16">{children}</main>
      </body>
    </html>
  )
}
