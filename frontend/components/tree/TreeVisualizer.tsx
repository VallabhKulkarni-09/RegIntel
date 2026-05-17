'use client'

import type { DocumentTree } from '@/lib/types'
import TreeNodeComponent from './TreeNode'
import { GitBranch, Layers, FileText, BookOpen } from 'lucide-react'

interface TreeVisualizerProps {
  tree: DocumentTree
  highlightedNodeId: string | null
  onHighlight: (nodeId: string | null) => void
}

export default function TreeVisualizer({
  tree,
  highlightedNodeId,
  onHighlight,
}: TreeVisualizerProps) {
  return (
    <div className="h-full flex flex-col">
      {/* Header */}
      <div className="flex-shrink-0 px-8 py-6">
        <div className="flex items-center gap-3 mb-2">
          <GitBranch className="w-5 h-5 text-[var(--text-secondary)] opacity-80" />
          <h2 className="text-lg font-medium text-[var(--text-primary)] tracking-tight">
            Semantic Navigator
          </h2>
        </div>
        <div className="flex items-center gap-3 text-[11px] text-[var(--text-muted)] font-light mt-2">
          <span className="font-mono">{tree.filename}</span>
          <span className="w-1 h-1 rounded-full bg-white/[0.1]" />
          <span>{tree.total_pages} pages</span>
          <span className="w-1 h-1 rounded-full bg-white/[0.1]" />
          <span>{tree.node_count} nodes</span>
        </div>
      </div>

      {/* Description */}
      {tree.description && (
        <div className="mx-8 mb-4 p-4 rounded-xl bg-white/[0.02] border border-white/[0.04]">
          <p className="text-xs text-[var(--text-secondary)] leading-relaxed font-light">
            {tree.description}
          </p>
        </div>
      )}

      {/* Depth legend */}
      <div className="flex-shrink-0 px-8 pb-4 flex items-center gap-6 text-[10px] text-[var(--text-muted)] uppercase tracking-widest font-medium opacity-60">
        <div className="flex items-center gap-2">
          <Layers className="w-3.5 h-3.5" />
          Module
        </div>
        <div className="flex items-center gap-2">
          <BookOpen className="w-3.5 h-3.5" />
          Section
        </div>
        <div className="flex items-center gap-2">
          <FileText className="w-3.5 h-3.5" />
          Subsection
        </div>
      </div>

      {/* Tree content */}
      <div className="flex-1 overflow-y-auto px-3 pb-4 space-y-0.5">
        {tree.root_nodes.map((node) => (
          <TreeNodeComponent
            key={node.node_id}
            node={node}
            highlightedNodeId={highlightedNodeId}
            onHighlight={onHighlight}
          />
        ))}
      </div>
    </div>
  )
}
