'use client'

import { useState } from 'react'
import { ChevronDown, ChevronUp, Shield, ShieldAlert, ShieldQuestion } from 'lucide-react'
import type { QAResponse } from '@/lib/types'
import CitationChip from './CitationChip'

interface QAMessageProps {
  role: 'user' | 'assistant'
  content: string
  response?: QAResponse
  onCitationClick: (nodeId: string) => void
}

export default function QAMessageComponent({
  role,
  content,
  response,
  onCitationClick,
}: QAMessageProps) {
  const [showReasoning, setShowReasoning] = useState(false)

  if (role === 'user') {
    return (
      <div className="flex justify-end mb-8 mt-4">
        <div className="max-w-[85%] px-5 py-4 border-r-2 border-[var(--accent-blue)]/50 text-[var(--text-primary)] text-base font-medium tracking-tight text-right opacity-90">
          {content}
        </div>
      </div>
    )
  }

  const confidenceConfig = {
    HIGH: {
      icon: <Shield className="w-3 h-3" />,
      label: 'High Confidence',
      className: 'text-emerald-400 bg-emerald-500/5 border-emerald-500/10 shadow-[0_0_10px_rgba(16,185,129,0.05)]',
    },
    MEDIUM: {
      icon: <ShieldQuestion className="w-3 h-3" />,
      label: 'Medium Confidence',
      className: 'text-amber-400 bg-amber-500/5 border-amber-500/10 shadow-[0_0_10px_rgba(245,158,11,0.05)]',
    },
    LOW: {
      icon: <ShieldAlert className="w-3 h-3" />,
      label: 'Low Confidence',
      className: 'text-red-400 bg-red-500/5 border-red-500/10 shadow-[0_0_10px_rgba(239,68,68,0.05)]',
    },
  }

  const isLowConfidence =
    response?.confidence === 'LOW' &&
    (content.includes('cannot be determined') ||
      content.includes('insufficient information'))

  const conf = response
    ? confidenceConfig[response.confidence] || confidenceConfig.LOW
    : null

  return (
    <div className={`flex justify-start mb-8 ${isLowConfidence ? 'opacity-70' : ''}`}>
      <div className="w-full max-w-[95%]">
        {/* Answer text block */}
        <div className="bg-white/[0.015] border border-white/[0.04] p-6 rounded-2xl shadow-sm text-[var(--text-primary)] leading-relaxed whitespace-pre-wrap font-light">
          {content}

          {/* Reasoning trace and meta */}
          {response && (
            <div className="mt-6 pt-5 border-t border-white/[0.04] space-y-5">
              
              <div className="flex items-center gap-4 flex-wrap">
                {conf && (
                  <div
                    className={`flex items-center gap-1.5 px-3 py-1.5 rounded-md text-[10px] uppercase tracking-widest font-medium border ${conf.className}`}
                  >
                    {conf.icon}
                    {conf.label}
                  </div>
                )}
                {response.tokens_used && (
                  <span className="text-[10px] text-[var(--text-muted)] font-mono uppercase tracking-widest opacity-60">
                    ~{response.tokens_used.toLocaleString()} tokens
                  </span>
                )}
              </div>

              {/* Reasoning steps */}
              {response.reasoning_steps.length > 0 && (
                <div>
                  <button
                    onClick={() => setShowReasoning(!showReasoning)}
                    className="flex items-center gap-2 text-xs text-[var(--text-secondary)] font-medium tracking-wide hover:text-[var(--text-primary)] transition-colors opacity-80"
                  >
                    {showReasoning ? (
                      <ChevronUp className="w-4 h-4" />
                    ) : (
                      <ChevronDown className="w-4 h-4" />
                    )}
                    Cognitive Trace ({response.reasoning_steps.length} steps)
                  </button>

                  {showReasoning && (
                    <div className="mt-3 ml-2 border-l border-white/[0.06] pl-5 space-y-3 py-1">
                      {response.reasoning_steps.map((step) => (
                        <div key={step.step_number} className="flex items-start gap-3">
                          <span className="font-mono text-[9px] text-[var(--accent-blue-light)] bg-[var(--accent-blue)]/10 border border-[var(--accent-blue)]/20 px-1.5 py-0.5 rounded-sm flex-shrink-0 mt-0.5 shadow-[0_0_10px_rgba(79,70,229,0.1)]">
                            0{step.step_number}
                          </span>
                          <p className="text-[11px] text-[var(--text-muted)] leading-relaxed font-light">
                            {step.action}
                          </p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {/* Citations */}
              {response.citations.length > 0 && (
                <div>
                  <p className="text-[10px] text-[var(--text-muted)] uppercase tracking-widest font-medium mb-3 opacity-60">
                    Sources Context
                  </p>
                  <div className="flex flex-wrap gap-2.5">
                    {response.citations.map((c, i) => (
                      <CitationChip
                        key={i}
                        citation={c}
                        onClick={onCitationClick}
                      />
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {isLowConfidence && (
            <p className="text-[10px] text-[var(--text-muted)] italic mt-4 opacity-70">
              The provided document may not contain enough information to conclusively answer this query.
            </p>
          )}
        </div>
      </div>
    </div>
  )
}
