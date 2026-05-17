'use client'

import type { DocumentMeta } from '@/lib/types'
import DocumentCard from './DocumentCard'
import { FileText } from 'lucide-react'

interface DocumentListProps {
  documents: DocumentMeta[]
  onRefresh: () => void
}

export default function DocumentList({ documents, onRefresh }: DocumentListProps) {
  if (documents.length === 0) {
    return (
      <div className="text-center py-20">
        <div className="w-16 h-16 rounded-3xl bg-white/[0.02] border border-white/[0.05] flex items-center justify-center mx-auto mb-6 shadow-sm">
          <FileText className="w-7 h-7 text-[var(--text-muted)] opacity-60" />
        </div>
        <h3 className="text-lg font-medium text-[var(--text-primary)] tracking-tight">
          No documents yet
        </h3>
        <p className="text-sm text-[var(--text-secondary)] mt-2 font-light">
          Upload a PDF above to get started
        </p>
      </div>
    )
  }

  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
      {documents.map((doc) => (
        <DocumentCard key={doc.doc_id} doc={doc} onDelete={onRefresh} />
      ))}
    </div>
  )
}
