'use client'

import { useCallback, useState } from 'react'
import { useDropzone } from 'react-dropzone'
import { Upload, FolderOpen, AlertCircle } from 'lucide-react'
import { documentsApi } from '@/lib/api'

interface DropZoneProps {
  onUploadComplete: () => void
}

export default function DropZone({ onUploadComplete }: DropZoneProps) {
  const [uploading, setUploading] = useState(false)
  const [progress, setProgress] = useState(0)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  const onDrop = useCallback(
    async (acceptedFiles: File[]) => {
      const pdfFiles = acceptedFiles.filter((f) =>
        f.name.toLowerCase().endsWith('.pdf')
      )

      if (pdfFiles.length === 0) {
        setError('Only PDF files are supported')
        return
      }

      setError('')
      setUploading(true)
      setProgress(0)

      if (acceptedFiles.length > pdfFiles.length) {
        setMessage(
          `${pdfFiles.length} PDFs found (${acceptedFiles.length - pdfFiles.length} non-PDF files skipped)`
        )
      }

      try {
        if (pdfFiles.length === 1) {
          setMessage(`Uploading ${pdfFiles[0].name}...`)
          await documentsApi.upload(pdfFiles[0], setProgress)
          setMessage('Indexing started...')
        } else {
          setMessage(
            `Uploading ${pdfFiles.length} PDFs...`
          )
          await documentsApi.uploadBatch(pdfFiles, setProgress)
          setMessage(`${pdfFiles.length} documents queued for indexing`)
        }
        setTimeout(() => {
          setUploading(false)
          setMessage('')
          setProgress(0)
          onUploadComplete()
        }, 2000)
      } catch (err) {
        setError('Upload failed. Make sure the backend is running on port 8000.')
        setUploading(false)
        setProgress(0)
      }
    },
    [onUploadComplete]
  )

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'application/pdf': ['.pdf'] },
    disabled: uploading,
  })

  return (
    <div className="w-full">
      <div
        {...getRootProps()}
        className={`
          relative rounded-3xl p-12 text-center cursor-pointer overflow-hidden
          spring-transition group border
          ${
            isDragActive
              ? 'bg-[var(--accent-blue)]/5 border-[var(--accent-blue)]/30 shadow-[0_0_60px_-15px_rgba(79,70,229,0.2)] scale-[1.02]'
              : 'bg-white/[0.02] border-white/[0.05] hover:bg-white/[0.03] hover:border-white/[0.08]'
          }
          ${uploading ? 'pointer-events-none opacity-80' : ''}
        `}
      >
        <input {...getInputProps()} />

        {/* Ambient glow effect inside the dropzone */}
        <div className={`absolute inset-0 pointer-events-none transition-opacity duration-700 ${isDragActive ? 'opacity-100' : 'opacity-0'}`}>
          <div className="absolute inset-0 bg-gradient-to-b from-[var(--accent-blue)]/10 to-transparent" />
        </div>

        <div className="relative z-10 flex flex-col items-center gap-5">
          <div
            className={`
              w-16 h-16 rounded-2xl flex items-center justify-center spring-transition
              ${
                isDragActive
                  ? 'bg-[var(--accent-blue)]/20 shadow-[0_0_30px_rgba(79,70,229,0.3)]'
                  : 'bg-white/[0.04] group-hover:bg-white/[0.06] group-hover:-translate-y-1'
              }
            `}
          >
            {isDragActive ? (
              <FolderOpen className="w-7 h-7 text-[var(--accent-blue-light)]" />
            ) : (
              <Upload className="w-7 h-7 text-[var(--text-secondary)] group-hover:text-[var(--text-primary)] transition-colors duration-300" />
            )}
          </div>

          <div>
            <p className="text-[var(--text-primary)] font-medium text-lg tracking-tight">
              {isDragActive
                ? 'Drop to upload'
                : 'Drag & drop submissions'}
            </p>
            <p className="text-sm text-[var(--text-secondary)] mt-1.5 font-light">
              CTD, NDA, IND, BLA — up to 200MB per file
            </p>
          </div>

          {!uploading && (
            <button className="px-6 py-2.5 bg-white/[0.05] hover:bg-white/[0.1] border border-white/[0.05] text-[var(--text-primary)] text-sm font-medium rounded-xl transition-colors duration-300 backdrop-blur-md mt-2">
              Browse Files
            </button>
          )}
        </div>

        {uploading && (
          <div className="relative z-10 mt-8 space-y-4">
            <div className="w-full max-w-xs mx-auto bg-white/[0.05] rounded-full h-1 overflow-hidden">
              <div
                className="h-full bg-gradient-to-r from-[var(--accent-blue)] to-[var(--accent-blue-light)] rounded-full transition-all duration-300 ease-out"
                style={{ width: `${progress}%` }}
              />
            </div>
            {message && (
              <div className="flex items-center justify-center gap-2 text-sm text-[var(--text-primary)] font-light">
                <span className="w-1.5 h-1.5 rounded-full bg-[var(--accent-blue)] animate-pulse-glow" />
                {message}
              </div>
            )}
          </div>
        )}
      </div>

      {error && (
        <div className="mt-3 flex items-center gap-2 text-sm text-[var(--error)] bg-[var(--error)]/10 px-4 py-2 rounded-lg">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          {error}
        </div>
      )}

      <p className="text-xs text-[var(--text-muted)] mt-3 text-center">
        Indexing takes 2–5 minutes per document depending on length
      </p>
    </div>
  )
}
