'use client'

import type { Citation } from '@/lib/types'

interface CitationChipProps {
  citation: Citation
  onClick: (nodeId: string) => void
}

export default function CitationChip({ citation, onClick }: CitationChipProps) {
  return (
    <button
      onClick={() => onClick(citation.node_id)}
      className="inline-flex items-center gap-2 px-3 py-1.5 rounded-lg text-[11px] font-medium
        bg-[var(--accent-amber)]/5 text-[var(--accent-amber-light)] border border-[var(--accent-amber)]/10
        hover:bg-[var(--accent-amber)]/10 hover:border-[var(--accent-amber)]/30
        shadow-[inset_0_0_10px_rgba(217,119,6,0.05)] hover:shadow-[0_0_15px_rgba(217,119,6,0.15)]
        spring-transition cursor-pointer group"
      title={citation.relevance_snippet}
    >
      <span className="font-mono text-[9px] opacity-60 group-hover:opacity-80 transition-opacity">
        {citation.node_id}
      </span>
      <span className="truncate max-w-[180px] font-light tracking-tight">{citation.section_title}</span>
      <span className="font-mono text-[9px] opacity-60 group-hover:opacity-80 transition-opacity">
        pp. {citation.start_page}–{citation.end_page}
      </span>
    </button>
  )
}
