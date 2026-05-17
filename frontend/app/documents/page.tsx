'use client'

import { useState, useEffect, useCallback } from 'react'
import DropZone from '@/components/documents/DropZone'
import DocumentList from '@/components/documents/DocumentList'
import { documentsApi } from '@/lib/api'
import type { DocumentMeta } from '@/lib/types'
import { AlertTriangle } from 'lucide-react'

export default function DocumentsPage() {
  const [documents, setDocuments] = useState<DocumentMeta[]>([])
  const [loading, setLoading] = useState(true)
  const [backendError, setBackendError] = useState(false)

  const fetchDocuments = useCallback(async () => {
    try {
      const data = await documentsApi.list()
      setDocuments(data.documents)
      setBackendError(false)
    } catch {
      setBackendError(true)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    fetchDocuments()
  }, [fetchDocuments])

  // Poll for indexing status updates
  useEffect(() => {
    const pendingDocs = documents.filter(
      (d) => d.indexing_status === 'pending' || d.indexing_status === 'indexing'
    )
    if (pendingDocs.length === 0) return

    const interval = setInterval(async () => {
      try {
        const updated = await documentsApi.list()
        setDocuments(updated.documents)
        const stillPending = updated.documents.filter(
          (d) =>
            d.indexing_status === 'pending' || d.indexing_status === 'indexing'
        )
        if (stillPending.length === 0) clearInterval(interval)
      } catch {}
    }, 5000)

    return () => clearInterval(interval)
  }, [documents])

  return (
    <div className="max-w-6xl mx-auto px-8 py-12">
      {/* Backend connection error banner */}
      {backendError && (
        <div className="mb-6 flex items-center gap-3 px-5 py-3 rounded-xl bg-[var(--error)]/10 border border-[var(--error)]/20 text-[var(--error)]">
          <AlertTriangle className="w-5 h-5 flex-shrink-0" />
          <p className="text-sm">
            Cannot connect to RegIntel backend. Make sure the server is running on port 8000.
          </p>
        </div>
      )}

      {/* Upload zone */}
      <section className="mb-16">
        <DropZone onUploadComplete={fetchDocuments} />
      </section>

      {/* Document library */}
      <section>
        <div className="flex items-center justify-between mb-5">
          <h2 className="text-lg font-medium text-[var(--text-primary)] tracking-tight">
            Document Library
          </h2>
          {documents.length > 0 && (
            <span className="text-sm text-[var(--text-muted)] font-mono">
              {documents.length} document{documents.length !== 1 ? 's' : ''}
            </span>
          )}
        </div>

        {loading ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="h-40 rounded-xl animate-shimmer"
              />
            ))}
          </div>
        ) : (
          <DocumentList documents={documents} onRefresh={fetchDocuments} />
        )}
      </section>
    </div>
  )
}
