'use client'

import type { TreeNode } from '@/lib/types'

interface TreeNodeDetailProps {
  node: TreeNode | null
}

export default function TreeNodeDetail({ node }: TreeNodeDetailProps) {
  if (!node) return null

  return (
    <div className="p-4 bg-[var(--bg-secondary)] border border-[var(--border-color)] rounded-xl">
      <div className="flex items-center gap-2 mb-2">
        <span className="font-mono text-[10px] px-1.5 py-0.5 rounded bg-[var(--bg-tertiary)] text-[var(--accent-blue)]">
          {node.node_id}
        </span>
        <span className="font-mono text-[10px] text-[var(--text-muted)]">
          Depth {node.depth}
        </span>
      </div>
      <h3 className="text-sm font-medium text-[var(--text-primary)] mb-1">
        {node.title}
      </h3>
      <p className="text-xs text-[var(--text-secondary)] font-mono mb-3">
        Pages {node.start_page}–{node.end_page}
      </p>
      {node.summary && (
        <p className="text-xs text-[var(--text-secondary)] leading-relaxed">
          {node.summary}
        </p>
      )}
      {node.children.length > 0 && (
        <p className="text-[10px] text-[var(--text-muted)] mt-2">
          {node.children.length} child section{node.children.length > 1 ? 's' : ''}
        </p>
      )}
    </div>
  )
}
