'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import {
  FileText,
  Trash2,
  RefreshCw,
  AlertCircle,
  Loader2,
  CheckCircle2,
  Clock,
} from 'lucide-react'
import type { DocumentMeta } from '@/lib/types'
import { documentsApi, indexingApi } from '@/lib/api'

interface DocumentCardProps {
  doc: DocumentMeta
  onDelete: () => void
}

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

function formatDate(iso: string): string {
  const d = new Date(iso)
  return d.toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export default function DocumentCard({ doc, onDelete }: DocumentCardProps) {
  const router = useRouter()
  const [showConfirm, setShowConfirm] = useState(false)
  const [deleting, setDeleting] = useState(false)

  const handleClick = () => {
    if (doc.indexing_status === 'complete') {
      router.push(`/documents/${doc.doc_id}`)
    }
  }

  const handleDelete = async (e: React.MouseEvent) => {
    e.stopPropagation()
    if (!showConfirm) {
      setShowConfirm(true)
      setTimeout(() => setShowConfirm(false), 3000)
      return
    }
    setDeleting(true)
    try {
      await documentsApi.delete(doc.doc_id)
      onDelete()
    } catch {
      setDeleting(false)
    }
  }

  const handleRetry = async (e: React.MouseEvent) => {
    e.stopPropagation()
    try {
      await indexingApi.reindex(doc.doc_id)
      onDelete() // triggers refresh
    } catch {}
  }

  const statusConfig = {
    pending: {
      icon: <Clock className="w-3.5 h-3.5" />,
      label: 'Pending',
      className:
        'bg-gray-500/10 text-gray-400 border-gray-500/20 animate-pulse-glow',
    },
    indexing: {
      icon: <Loader2 className="w-3.5 h-3.5 animate-spin-slow" />,
      label: 'Indexing',
      className: 'bg-blue-500/10 text-blue-400 border-blue-500/20',
    },
    complete: {
      icon: <CheckCircle2 className="w-3.5 h-3.5" />,
      label: 'Ready',
      className: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
    },
    failed: {
      icon: <AlertCircle className="w-3.5 h-3.5" />,
      label: 'Failed',
      className: 'bg-red-500/10 text-red-400 border-red-500/20',
    },
  }

  const status = statusConfig[doc.indexing_status]

  return (
    <div
      onClick={handleClick}
      className={`
        group relative rounded-2xl bg-white/[0.015] border border-white/[0.04] shadow-[inset_0_1px_1px_rgba(255,255,255,0.02)]
        p-5 spring-transition
        ${
          doc.indexing_status === 'complete'
            ? 'cursor-pointer hover:bg-white/[0.03] hover:border-white/[0.08] hover:-translate-y-1 hover:shadow-[0_8px_30px_rgb(0,0,0,0.4)]'
            : 'cursor-default'
        }
      `}
    >
      {/* Delete button */}
      <button
        onClick={handleDelete}
        disabled={deleting}
        className={`
          absolute top-3 right-3 p-2 rounded-xl spring-transition
          ${
            showConfirm
              ? 'bg-red-500/20 text-red-400'
              : 'opacity-0 group-hover:opacity-100 text-[var(--text-muted)] hover:text-red-400 hover:bg-red-500/10'
          }
        `}
        title={showConfirm ? 'Click again to confirm' : 'Delete document'}
      >
        <Trash2 className="w-4 h-4" />
      </button>

      {/* File icon + name */}
      <div className="flex items-start gap-4 mb-5">
        <div className="w-10 h-10 rounded-xl bg-white/[0.04] border border-white/[0.05] flex items-center justify-center flex-shrink-0 shadow-sm">
          <FileText className="w-5 h-5 text-[var(--text-primary)] opacity-80" />
        </div>
        <div className="min-w-0 flex-1 pr-6 pt-0.5">
          <h3 className="text-sm font-medium text-[var(--text-primary)] truncate tracking-tight">
            {doc.filename}
          </h3>
          <p className="text-[11px] text-[var(--text-secondary)] mt-1 font-light">
            {formatDate(doc.uploaded_at)}
          </p>
        </div>
      </div>

      {/* Stats row */}
      <div className="flex items-center gap-3 mb-5 text-[11px] text-[var(--text-secondary)] font-light">
        <span className="font-mono bg-white/[0.03] px-2 py-0.5 rounded-md border border-white/[0.02]">{doc.page_count} pages</span>
        <span className="w-1 h-1 rounded-full bg-[var(--text-muted)] opacity-50" />
        <span className="font-mono bg-white/[0.03] px-2 py-0.5 rounded-md border border-white/[0.02]">{formatFileSize(doc.file_size_bytes)}</span>
      </div>

      {/* Status badge */}
      <div className="flex items-center justify-between">
        <div
          className={`flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[10px] uppercase tracking-wider font-medium border ${status.className}`}
        >
          {status.icon}
          {status.label}
        </div>

        {doc.indexing_status === 'failed' && (
          <button
            onClick={handleRetry}
            className="flex items-center gap-1.5 text-xs text-[var(--text-secondary)] hover:text-[var(--text-primary)] transition-colors"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Retry
          </button>
        )}
      </div>

      {/* Error message */}
      {doc.indexing_status === 'failed' && doc.error_message && (
        <p className="mt-4 text-xs text-red-400/80 bg-red-500/5 border border-red-500/10 px-3 py-2 rounded-xl line-clamp-2 leading-relaxed">
          {doc.error_message}
        </p>
      )}

      {/* Progress Bar */}
      {doc.indexing_status === 'indexing' && (
        <div className="mt-4">
          <div className="flex justify-between items-center mb-1.5">
            <span className="text-[10px] text-[var(--text-secondary)] font-light truncate max-w-[150px]">
              {doc.progress_message || 'Initializing...'}
            </span>
            <span className="text-[10px] font-mono text-[var(--accent-blue-light)]">
              {Math.round(doc.progress_percent || 0)}%
            </span>
          </div>
          <div className="w-full bg-white/[0.04] h-1 rounded-full overflow-hidden">
            <div 
              className="h-full bg-[var(--accent-blue)] transition-all duration-500 ease-out"
              style={{ width: `${Math.round(doc.progress_percent || 0)}%` }}
            />
          </div>
        </div>
      )}
    </div>
  )
}
