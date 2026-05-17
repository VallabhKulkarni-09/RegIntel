'use client'

import { useState, useEffect, useCallback, use } from 'react'
import { useRouter } from 'next/navigation'
import { ArrowLeft, Loader2 } from 'lucide-react'
import TreeVisualizer from '@/components/tree/TreeVisualizer'
import QAPanel from '@/components/qa/QAPanel'
import { documentsApi, indexingApi } from '@/lib/api'
import type { DocumentMeta, DocumentTree } from '@/lib/types'

export default function DocumentDetailPage({
  params,
}: {
  params: Promise<{ docId: string }>
}) {
  const { docId } = use(params)
  const router = useRouter()
  const [meta, setMeta] = useState<DocumentMeta | null>(null)
  const [tree, setTree] = useState<DocumentTree | null>(null)
  const [highlightedNodeId, setHighlightedNodeId] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const fetchData = useCallback(async () => {
    try {
      const docMeta = await documentsApi.get(docId)
      setMeta(docMeta)

      if (docMeta.indexing_status === 'complete') {
        const docTree = await indexingApi.getTree(docId)
        setTree(docTree)
      }
    } catch {
      setError('Failed to load document. Check backend connection.')
    } finally {
      setLoading(false)
    }
  }, [docId])

  useEffect(() => {
    fetchData()
  }, [fetchData])

  // Poll for indexing if not complete
  useEffect(() => {
    if (!meta || meta.indexing_status === 'complete' || meta.indexing_status === 'failed') return

    const interval = setInterval(async () => {
      try {
        const updated = await documentsApi.get(docId)
        setMeta(updated)
        if (updated.indexing_status === 'complete') {
          clearInterval(interval)
          const docTree = await indexingApi.getTree(docId)
          setTree(docTree)
        } else if (updated.indexing_status === 'failed') {
          clearInterval(interval)
        }
      } catch {}
    }, 3000)

    return () => clearInterval(interval)
  }, [meta, docId])

  const handleCitationClick = useCallback((nodeId: string) => {
    setHighlightedNodeId(nodeId)
    // Clear highlight after 5 seconds
    setTimeout(() => setHighlightedNodeId(null), 5000)
  }, [])

  if (loading) {
    return (
      <div className="h-[calc(100vh-4rem)] flex items-center justify-center">
        <div className="flex items-center gap-3">
          <Loader2 className="w-6 h-6 text-[var(--accent-blue)] animate-spin" />
          <span className="text-[var(--text-secondary)]">Loading document...</span>
        </div>
      </div>
    )
  }

  if (error || !meta) {
    return (
      <div className="h-[calc(100vh-4rem)] flex items-center justify-center">
        <div className="text-center">
          <p className="text-[var(--text-secondary)] mb-4">{error || 'Document not found'}</p>
          <button
            onClick={() => router.push('/documents')}
            className="text-sm text-[var(--accent-blue)] hover:underline"
          >
            ← Back to documents
          </button>
        </div>
      </div>
    )
  }

  const isIndexed = meta.indexing_status === 'complete' && tree !== null

  return (
    <div className="h-[calc(100vh-4rem)] flex flex-col bg-[var(--bg-primary)]">
      {/* Top bar */}
      <div className="flex-shrink-0 px-8 py-4 border-b border-white/[0.04] bg-[var(--bg-primary)] flex items-center gap-5 z-10">
        <button
          onClick={() => router.push('/documents')}
          className="p-2 rounded-xl hover:bg-white/[0.04] transition-colors"
        >
          <ArrowLeft className="w-4 h-4 text-[var(--text-secondary)]" />
        </button>
        <div className="min-w-0">
          <h1 className="text-base font-semibold text-[var(--text-primary)] truncate tracking-tight">
            {meta.filename}
          </h1>
          <p className="text-[11px] text-[var(--text-muted)] font-mono mt-0.5">
            {meta.page_count} pages · doc_{meta.doc_id.slice(0, 8)}
          </p>
        </div>
        {!isIndexed && (
          <div className="ml-auto flex items-center gap-2 text-xs text-[var(--accent-blue-light)]">
            <Loader2 className="w-4 h-4 animate-spin" />
            <span className="tracking-wide uppercase text-[10px]">{meta.indexing_status === 'indexing' ? 'Indexing' : 'Pending'}</span>
          </div>
        )}
      </div>

      {/* Two-panel layout */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left panel (40%) — Tree */}
        <div className="w-[40%] bg-white/[0.01] border-r border-white/[0.04] overflow-hidden">
          {isIndexed && tree ? (
            <TreeVisualizer
              tree={tree}
              highlightedNodeId={highlightedNodeId}
              onHighlight={setHighlightedNodeId}
            />
          ) : (
            <div className="h-full flex items-center justify-center">
              <div className="text-center px-8 w-full max-w-sm">
                <Loader2 className="w-6 h-6 text-[var(--text-muted)] opacity-50 animate-spin mx-auto mb-4" />
                <p className="text-sm text-[var(--text-primary)] tracking-tight mb-4">
                  Building cognitive map
                </p>
                <div className="w-full bg-white/[0.04] h-1 rounded-full overflow-hidden mb-2">
                  <div 
                    className="h-full bg-[var(--accent-blue)] transition-all duration-500 ease-out"
                    style={{ width: `${Math.round(meta?.progress_percent || 0)}%` }}
                  />
                </div>
                <div className="flex justify-between items-center">
                  <p className="text-[11px] text-[var(--text-secondary)] font-light truncate">
                    {meta?.progress_message || 'Initializing extraction...'}
                  </p>
                  <span className="text-[10px] font-mono text-[var(--text-muted)] ml-4">
                    {Math.round(meta?.progress_percent || 0)}%
                  </span>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Right panel (60%) — Q&A */}
        <div className="w-[60%] overflow-hidden bg-[var(--bg-primary)]">
          <QAPanel
            docId={docId}
            isIndexed={isIndexed}
            onCitationClick={handleCitationClick}
          />
        </div>
      </div>
    </div>
  )
}
