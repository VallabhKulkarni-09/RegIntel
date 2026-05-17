'use client'

import { useState, useRef, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { ChevronRight, FileText } from 'lucide-react'
import type { TreeNode as TreeNodeType } from '@/lib/types'

interface TreeNodeProps {
  node: TreeNodeType
  highlightedNodeId: string | null
  onHighlight: (nodeId: string | null) => void
}

export default function TreeNodeComponent({
  node,
  highlightedNodeId,
  onHighlight,
}: TreeNodeProps) {
  const [expanded, setExpanded] = useState(node.depth < 1)
  const ref = useRef<HTMLDivElement>(null)
  const hasChildren = node.children.length > 0
  const isHighlighted = highlightedNodeId === node.node_id

  if (isHighlighted && !expanded) {
    setExpanded(true)
  }

  useEffect(() => {
    if (isHighlighted && ref.current) {
      ref.current.scrollIntoView({ behavior: 'smooth', block: 'center' })
    }
  }, [isHighlighted])

  // Opacity decays slightly with depth to create atmospheric hierarchy
  const depthOpacity = Math.max(1 - node.depth * 0.15, 0.4)

  return (
    <div ref={ref} className="relative">
      <div
        onClick={() => {
          if (hasChildren) setExpanded(!expanded)
          onHighlight(node.node_id)
        }}
        className={`
          flex items-start gap-3 px-3 py-2.5 rounded-xl cursor-pointer
          spring-transition group border border-transparent
          ${
            isHighlighted
              ? 'bg-[var(--accent-amber)]/5 border-[var(--accent-amber)]/20 shadow-[inset_0_0_20px_rgba(217,119,6,0.1)]'
              : 'hover:bg-white/[0.03]'
          }
        `}
        style={{ marginLeft: `${node.depth * 20}px` }}
      >
        {/* Expand icon or leaf icon */}
        <div className="flex-shrink-0 mt-0.5 opacity-60 group-hover:opacity-100 transition-opacity">
          {hasChildren ? (
            <motion.div
              animate={{ rotate: expanded ? 90 : 0 }}
              transition={{ type: 'spring', bounce: 0, duration: 0.4 }}
            >
              <ChevronRight className="w-4 h-4 text-[var(--text-primary)]" />
            </motion.div>
          ) : (
            <FileText className="w-4 h-4 text-[var(--text-muted)]" />
          )}
        </div>

        {/* Node content */}
        <div className="flex-1 min-w-0" style={{ opacity: isHighlighted ? 1 : depthOpacity }}>
          <div className="flex items-center gap-2.5 flex-wrap">
            <span className="font-mono text-[10px] px-1.5 py-0.5 rounded-md bg-white/[0.04] text-[var(--text-secondary)] flex-shrink-0 tracking-wider">
              {node.node_id}
            </span>
            <span className={`text-sm tracking-tight text-[var(--text-primary)] truncate ${node.depth === 0 ? 'font-medium' : 'font-light'}`}>
              {node.title}
            </span>
            <span className="font-mono text-[10px] text-[var(--text-muted)] flex-shrink-0">
              pp. {node.start_page}–{node.end_page}
            </span>
          </div>

          {/* Summary (shown on expand) */}
          <AnimatePresence>
            {expanded && node.summary && (
              <motion.p
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: 'auto' }}
                exit={{ opacity: 0, height: 0 }}
                transition={{ type: 'spring', bounce: 0, duration: 0.4 }}
                className="text-xs text-[var(--text-secondary)] mt-2 leading-relaxed font-light"
              >
                {node.summary}
              </motion.p>
            )}
          </AnimatePresence>
        </div>
      </div>

      {/* Children */}
      <AnimatePresence>
        {expanded && hasChildren && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ type: 'spring', bounce: 0, duration: 0.4 }}
            className="overflow-hidden"
          >
            {node.children.map((child) => (
              <TreeNodeComponent
                key={child.node_id}
                node={child}
                highlightedNodeId={highlightedNodeId}
                onHighlight={onHighlight}
              />
            ))}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
