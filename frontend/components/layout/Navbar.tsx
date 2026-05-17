'use client'

import Link from 'next/link'
import { GitBranch, FileText } from 'lucide-react'

export default function Navbar() {
  return (
    <nav className="fixed top-0 left-0 right-0 z-50 glass">
      <div className="max-w-7xl mx-auto px-6 h-16 flex items-center justify-between">
        <Link href="/documents" className="flex items-center gap-3 group">
          <div className="w-8 h-8 rounded-lg bg-white/[0.03] border border-white/[0.08] flex items-center justify-center shadow-sm group-hover:bg-white/[0.06] transition-colors duration-300">
            <GitBranch className="w-4 h-4 text-[var(--text-primary)] opacity-80" />
          </div>
          <div className="flex flex-col justify-center">
            <h1 className="text-base font-semibold text-[var(--text-primary)] leading-none tracking-tight">
              RegIntel
            </h1>
            <p className="text-[9px] text-[var(--text-secondary)] tracking-widest uppercase mt-1 opacity-70">
              Intelligence
            </p>
          </div>
        </Link>
        <div className="flex items-center gap-4">
          <Link
            href="/documents"
            className="flex items-center gap-2 px-3 py-1.5 rounded-md text-sm text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-white/[0.04] transition-colors duration-300"
          >
            <FileText className="w-4 h-4 opacity-70" />
            Documents
          </Link>
          <div className="h-4 w-px bg-white/[0.08]" />
          <div className="flex items-center gap-2 text-[10px] text-[var(--text-muted)] font-mono uppercase tracking-wider">
            <span className="w-1.5 h-1.5 rounded-full bg-[var(--success)] animate-pulse-glow" />
            PageIndex
          </div>
        </div>
      </div>
    </nav>
  )
}