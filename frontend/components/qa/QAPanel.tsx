'use client'

import { useState, useRef, useEffect, useCallback } from 'react'
import { Send, Loader2, Sparkles } from 'lucide-react'
import type { QAMessage } from '@/lib/types'
import { qaApi } from '@/lib/api'
import QAMessageComponent from './QAMessage'

interface QAPanelProps {
  docId: string
  isIndexed: boolean
  onCitationClick: (nodeId: string) => void
}

const EXAMPLE_QUESTIONS = [
  'What are the key pharmacokinetic parameters and how do they support the proposed dosing?',
  'Summarize the safety findings and cross-reference them with the risk management section',
  'What clinical evidence supports the efficacy claims in this submission?',
  'Describe the manufacturing process controls and how they ensure product quality',
]

export default function QAPanel({
  docId,
  isIndexed,
  onCitationClick,
}: QAPanelProps) {
  const [messages, setMessages] = useState<QAMessage[]>([])
  const [input, setInput] = useState('')
  const [isAnswering, setIsAnswering] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleSend = useCallback(async () => {
    const question = input.trim()
    if (!question || isAnswering || !isIndexed) return

    setInput('')
    const userMsg: QAMessage = {
      role: 'user',
      content: question,
      timestamp: new Date().toISOString(),
    }
    setMessages((prev) => [...prev, userMsg])
    setIsAnswering(true)

    try {
      const history = messages.map((m) => ({
        role: m.role,
        content: m.content,
      }))

      const response = await qaApi.ask(docId, question, history)

      const assistantMsg: QAMessage = {
        role: 'assistant',
        content: response.answer,
        response,
        timestamp: new Date().toISOString(),
      }
      setMessages((prev) => [...prev, assistantMsg])
    } catch (err) {
      const errorMsg: QAMessage = {
        role: 'assistant',
        content: 'Failed to get an answer. Please check the backend connection and try again.',
        timestamp: new Date().toISOString(),
      }
      setMessages((prev) => [...prev, errorMsg])
    } finally {
      setIsAnswering(false)
    }
  }, [input, isAnswering, isIndexed, docId, messages])

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div className="h-full flex flex-col bg-[var(--bg-primary)]">
      {/* Header */}
      <div className="flex-shrink-0 px-8 py-6 flex items-center justify-between z-10 bg-gradient-to-b from-[var(--bg-primary)] to-transparent pb-8">
        <div>
          <div className="flex items-center gap-3 mb-1">
            <Sparkles className="w-5 h-5 text-[var(--accent-amber)] opacity-80" />
            <h2 className="text-lg font-medium text-[var(--text-primary)] tracking-tight">
              Intelligence Workspace
            </h2>
          </div>
          <p className="text-xs text-[var(--text-secondary)] font-light mt-1.5">
            Ask complex questions. I reason across sections like a regulatory expert.
          </p>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-8 py-4 space-y-6">
        {messages.length === 0 && (
          <div className="text-center py-20">
            <div className="w-16 h-16 rounded-3xl bg-[var(--accent-amber)]/5 border border-[var(--accent-amber)]/10 flex items-center justify-center mx-auto mb-6 shadow-[0_0_40px_rgba(217,119,6,0.05)]">
              <Sparkles className="w-7 h-7 text-[var(--accent-amber)] opacity-70" />
            </div>
            <p className="text-[var(--text-primary)] tracking-tight text-lg mb-2">
              How can I help you analyze this submission?
            </p>
            <p className="text-sm text-[var(--text-secondary)] font-light">
              Multi-hop reasoning with precise section-level citations
            </p>
          </div>
        )}

        {messages.map((msg, i) => (
          <QAMessageComponent
            key={i}
            role={msg.role}
            content={msg.content}
            response={msg.response}
            onCitationClick={onCitationClick}
          />
        ))}

        {isAnswering && (
          <div className="flex justify-start mb-4">
            <div className="flex items-center gap-3 px-5 py-4 rounded-2xl bg-white/[0.02] border border-white/[0.04] shadow-sm">
              <Loader2 className="w-4 h-4 text-[var(--accent-blue-light)] animate-spin" />
              <span className="text-sm text-[var(--text-secondary)] font-light">
                Synthesizing response...
              </span>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} className="h-4" />
      </div>

      {/* Example questions */}
      {messages.length === 0 && (
        <div className="flex-shrink-0 px-8 pb-4">
          <p className="text-[10px] text-[var(--text-muted)] uppercase tracking-widest font-medium mb-3 opacity-60">
            Suggested Queries
          </p>
          <div className="grid grid-cols-1 gap-2">
            {EXAMPLE_QUESTIONS.map((q, i) => (
              <button
                key={i}
                onClick={() => setInput(q)}
                disabled={!isIndexed}
                className="text-left text-xs text-[var(--text-secondary)] font-light hover:text-[var(--text-primary)] bg-white/[0.015] hover:bg-white/[0.04] border border-white/[0.02] hover:border-white/[0.06] px-4 py-3 rounded-xl transition-all truncate disabled:opacity-30 spring-transition"
              >
                {q}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Input */}
      <div className="flex-shrink-0 px-8 pb-8 pt-2 bg-gradient-to-t from-[var(--bg-primary)] via-[var(--bg-primary)] to-transparent z-10">
        <div className="relative flex items-end gap-3 bg-white/[0.03] border border-white/[0.06] rounded-2xl p-2 focus-within:border-[var(--accent-blue)]/30 focus-within:bg-white/[0.04] transition-all duration-300 shadow-lg backdrop-blur-xl">
          <textarea
            ref={textareaRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={!isIndexed || isAnswering}
            placeholder={
              isIndexed
                ? 'Ask a question about this document...'
                : 'Cognitive map building in progress...'
            }
            rows={1}
            className="flex-1 bg-transparent text-sm text-[var(--text-primary)] placeholder-[var(--text-muted)] resize-none outline-none px-3 py-2 max-h-32 font-light leading-relaxed"
            style={{ minHeight: '40px' }}
          />
          <button
            onClick={handleSend}
            disabled={!input.trim() || !isIndexed || isAnswering}
            className="flex-shrink-0 p-2.5 rounded-xl bg-[var(--text-primary)] hover:bg-white text-[var(--bg-primary)] disabled:bg-white/[0.05] disabled:text-white/[0.2] disabled:cursor-not-allowed transition-colors duration-300"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
        <p className="text-[10px] text-[var(--text-muted)] mt-3 text-center font-mono opacity-50">
          ⇧ ↵ for newline · ↵ to send
        </p>
      </div>
    </div>
  )
}
