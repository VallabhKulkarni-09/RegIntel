'use client'

import { useState, useEffect, useCallback } from 'react'
import { X, Settings, CheckCircle2, AlertCircle, Loader2, Eye, EyeOff, ExternalLink, Zap } from 'lucide-react'
import { configApi } from '@/lib/api'

interface Provider {
  id: string
  label: string
  default_model: string
  key_env_var: string | null
  needs_api_key: boolean
}

interface Config {
  llm_model: string
  provider: string
  api_key_configured: boolean
  api_base: string | null
}

const PROVIDER_DOCS: Record<string, string> = {
  gemini:      'https://aistudio.google.com/apikey',
  openai:      'https://platform.openai.com/api-keys',
  groq:        'https://console.groq.com/keys',
  anthropic:   'https://console.anthropic.com/settings/keys',
  mistral:     'https://console.mistral.ai/api-keys',
  cohere:      'https://dashboard.cohere.com/api-keys',
  ollama:      'https://ollama.com/download',
  blackboxai:  'https://www.blackbox.ai',
  huggingface: 'https://huggingface.co/settings/tokens',
}

const PROVIDER_COLORS: Record<string, string> = {
  gemini:      '#4285F4',
  openai:      '#10A37F',
  groq:        '#F55036',
  anthropic:   '#D4A96A',
  mistral:     '#FF7000',
  cohere:      '#39C5BB',
  ollama:      '#A78BFA',
  blackboxai:  '#00D4FF',
  huggingface: '#FFD21E',
}

interface SettingsModalProps {
  isOpen: boolean
  onClose: () => void
}

export default function SettingsModal({ isOpen, onClose }: SettingsModalProps) {
  const [providers, setProviders] = useState<Provider[]>([])
  const [config, setConfig] = useState<Config | null>(null)
  const [selectedProvider, setSelectedProvider] = useState<string>('gemini')
  const [modelString, setModelString] = useState('')
  const [apiKey, setApiKey] = useState('')
  const [apiBase, setApiBase] = useState('')
  const [showKey, setShowKey] = useState(false)
  const [saving, setSaving] = useState(false)
  const [status, setStatus] = useState<'idle' | 'success' | 'error'>('idle')
  const [statusMsg, setStatusMsg] = useState('')
  const [loading, setLoading] = useState(true)

  const loadData = useCallback(async () => {
    setLoading(true)
    try {
      const [providersData, configData] = await Promise.all([
        configApi.providers(),
        configApi.get(),
      ])
      setProviders(providersData.providers)
      setConfig(configData)
      setSelectedProvider(configData.provider !== 'unknown' ? configData.provider : 'gemini')
      setModelString(configData.llm_model)
      setApiBase(configData.api_base ?? '')
    } catch {
      /* backend might not be up yet */
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    if (isOpen) {
      loadData()
      setStatus('idle')
      setApiKey('')
    }
  }, [isOpen, loadData])

  const currentProvider = providers.find((p) => p.id === selectedProvider)

  const handleProviderChange = (pid: string) => {
    setSelectedProvider(pid)
    const p = providers.find((pr) => pr.id === pid)
    if (p) setModelString(p.default_model)
    setApiKey('')
    setStatus('idle')
  }

  const handleSave = async () => {
    if (!modelString.trim()) {
      setStatus('error')
      setStatusMsg('Model string cannot be empty.')
      return
    }
    setSaving(true)
    setStatus('idle')
    try {
      const updated = await configApi.update({
        llm_model: modelString.trim(),
        api_key: apiKey.trim() || undefined,
        api_base: apiBase.trim() || undefined,
      })
      setConfig(updated)
      setStatus('success')
      setStatusMsg(`Saved! Now using ${updated.llm_model}`)
      setApiKey('')  // clear key from state after saving
    } catch (e: unknown) {
      setStatus('error')
      const msg = (e as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setStatusMsg(msg ?? 'Failed to save configuration.')
    } finally {
      setSaving(false)
    }
  }

  if (!isOpen) return null

  return (
    <div
      className="fixed inset-0 z-[100] flex items-center justify-center p-4"
      style={{ background: 'rgba(0,0,0,0.75)', backdropFilter: 'blur(8px)' }}
      onClick={(e) => e.target === e.currentTarget && onClose()}
    >
      <div
        className="relative w-full max-w-2xl rounded-2xl overflow-hidden"
        style={{
          background: 'linear-gradient(160deg, #141416 0%, #0f0f12 100%)',
          border: '1px solid rgba(255,255,255,0.07)',
          boxShadow: '0 32px 80px rgba(0,0,0,0.8), 0 0 0 1px rgba(255,255,255,0.04)',
        }}
      >
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-5" style={{ borderBottom: '1px solid rgba(255,255,255,0.06)' }}>
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg flex items-center justify-center" style={{ background: 'rgba(79,70,229,0.15)', border: '1px solid rgba(79,70,229,0.3)' }}>
              <Settings className="w-4 h-4" style={{ color: '#6366f1' }} />
            </div>
            <div>
              <h2 className="text-sm font-semibold" style={{ color: '#fafafa' }}>LLM Provider Settings</h2>
              <p className="text-xs" style={{ color: '#71717a' }}>Configure your AI model and API key</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="w-8 h-8 rounded-lg flex items-center justify-center transition-colors"
            style={{ color: '#71717a' }}
            onMouseEnter={e => (e.currentTarget.style.background = 'rgba(255,255,255,0.06)')}
            onMouseLeave={e => (e.currentTarget.style.background = 'transparent')}
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {loading ? (
          <div className="flex items-center justify-center py-20">
            <Loader2 className="w-6 h-6 animate-spin" style={{ color: '#6366f1' }} />
          </div>
        ) : (
          <div className="p-6 space-y-6">
            {/* Current status banner */}
            {config && (
              <div className="flex items-center gap-3 px-4 py-3 rounded-xl" style={{ background: 'rgba(255,255,255,0.03)', border: '1px solid rgba(255,255,255,0.06)' }}>
                {config.api_key_configured ? (
                  <CheckCircle2 className="w-4 h-4 flex-shrink-0" style={{ color: '#10b981' }} />
                ) : (
                  <AlertCircle className="w-4 h-4 flex-shrink-0" style={{ color: '#f59e0b' }} />
                )}
                <span className="text-xs" style={{ color: '#a1a1aa' }}>
                  {config.api_key_configured
                    ? <>Currently using <span className="font-mono" style={{ color: '#fafafa' }}>{config.llm_model}</span> — key configured ✓</>
                    : <>No API key configured for <span className="font-mono" style={{ color: '#fafafa' }}>{config.llm_model || 'no model set'}</span></>
                  }
                </span>
              </div>
            )}

            {/* Provider grid */}
            <div>
              <label className="block text-xs font-medium mb-3" style={{ color: '#71717a', letterSpacing: '0.08em', textTransform: 'uppercase' }}>
                Provider
              </label>
              <div className="grid grid-cols-3 gap-2">
                {providers.map((p) => {
                  const color = PROVIDER_COLORS[p.id] ?? '#6366f1'
                  const active = selectedProvider === p.id
                  return (
                    <button
                      key={p.id}
                      onClick={() => handleProviderChange(p.id)}
                      className="flex flex-col items-start gap-1.5 px-3 py-3 rounded-xl text-left transition-all duration-200"
                      style={{
                        background: active ? `${color}18` : 'rgba(255,255,255,0.02)',
                        border: `1px solid ${active ? color + '55' : 'rgba(255,255,255,0.06)'}`,
                        boxShadow: active ? `0 0 16px ${color}20` : 'none',
                      }}
                    >
                      <span className="text-xs font-medium" style={{ color: active ? color : '#a1a1aa' }}>{p.label}</span>
                      {!p.needs_api_key && (
                        <span className="text-[10px] px-1.5 py-0.5 rounded" style={{ background: 'rgba(16,185,129,0.15)', color: '#10b981' }}>
                          No key needed
                        </span>
                      )}
                    </button>
                  )
                })}
              </div>
            </div>

            {/* Model string */}
            <div>
              <label className="block text-xs font-medium mb-2" style={{ color: '#71717a', letterSpacing: '0.08em', textTransform: 'uppercase' }}>
                Model
              </label>
              <input
                type="text"
                value={modelString}
                onChange={(e) => setModelString(e.target.value)}
                placeholder="e.g. gemini/gemini-2.5-flash"
                className="w-full px-4 py-2.5 rounded-xl text-sm font-mono outline-none transition-all"
                style={{
                  background: 'rgba(255,255,255,0.03)',
                  border: '1px solid rgba(255,255,255,0.08)',
                  color: '#fafafa',
                }}
                onFocus={e => (e.target.style.borderColor = 'rgba(99,102,241,0.5)')}
                onBlur={e => (e.target.style.borderColor = 'rgba(255,255,255,0.08)')}
              />
              <p className="text-xs mt-1.5" style={{ color: '#52525b' }}>
                Any LiteLLM model string — provider/model-name format
              </p>
            </div>

            {/* API Key */}
            {currentProvider?.needs_api_key && (
              <div>
                <div className="flex items-center justify-between mb-2">
                  <label className="text-xs font-medium" style={{ color: '#71717a', letterSpacing: '0.08em', textTransform: 'uppercase' }}>
                    API Key
                  </label>
                  {PROVIDER_DOCS[selectedProvider] && (
                    <a
                      href={PROVIDER_DOCS[selectedProvider]}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="flex items-center gap-1 text-xs transition-colors"
                      style={{ color: '#52525b' }}
                      onMouseEnter={e => (e.currentTarget.style.color = '#6366f1')}
                      onMouseLeave={e => (e.currentTarget.style.color = '#52525b')}
                    >
                      Get API key <ExternalLink className="w-3 h-3" />
                    </a>
                  )}
                </div>
                <div className="relative">
                  <input
                    type={showKey ? 'text' : 'password'}
                    value={apiKey}
                    onChange={(e) => setApiKey(e.target.value)}
                    placeholder={config?.api_key_configured ? '••••••••  (leave blank to keep existing)' : 'Paste your API key here'}
                    className="w-full px-4 py-2.5 pr-10 rounded-xl text-sm font-mono outline-none transition-all"
                    style={{
                      background: 'rgba(255,255,255,0.03)',
                      border: '1px solid rgba(255,255,255,0.08)',
                      color: '#fafafa',
                    }}
                    onFocus={e => (e.target.style.borderColor = 'rgba(99,102,241,0.5)')}
                    onBlur={e => (e.target.style.borderColor = 'rgba(255,255,255,0.08)')}
                  />
                  <button
                    type="button"
                    onClick={() => setShowKey(!showKey)}
                    className="absolute right-3 top-1/2 -translate-y-1/2"
                    style={{ color: '#52525b' }}
                  >
                    {showKey ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>
            )}

            {/* Custom Base URL (advanced, collapsible) */}
            {selectedProvider === 'ollama' && (
              <div>
                <label className="block text-xs font-medium mb-2" style={{ color: '#71717a', letterSpacing: '0.08em', textTransform: 'uppercase' }}>
                  Ollama Base URL
                </label>
                <input
                  type="text"
                  value={apiBase}
                  onChange={(e) => setApiBase(e.target.value)}
                  placeholder="http://localhost:11434"
                  className="w-full px-4 py-2.5 rounded-xl text-sm font-mono outline-none transition-all"
                  style={{
                    background: 'rgba(255,255,255,0.03)',
                    border: '1px solid rgba(255,255,255,0.08)',
                    color: '#fafafa',
                  }}
                  onFocus={e => (e.target.style.borderColor = 'rgba(167,139,250,0.5)')}
                  onBlur={e => (e.target.style.borderColor = 'rgba(255,255,255,0.08)')}
                />
              </div>
            )}

            {/* Status feedback */}
            {status !== 'idle' && (
              <div
                className="flex items-center gap-2 px-4 py-3 rounded-xl text-sm"
                style={{
                  background: status === 'success' ? 'rgba(16,185,129,0.1)' : 'rgba(239,68,68,0.1)',
                  border: `1px solid ${status === 'success' ? 'rgba(16,185,129,0.25)' : 'rgba(239,68,68,0.25)'}`,
                  color: status === 'success' ? '#10b981' : '#ef4444',
                }}
              >
                {status === 'success'
                  ? <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
                  : <AlertCircle className="w-4 h-4 flex-shrink-0" />}
                {statusMsg}
              </div>
            )}

            {/* Save button */}
            <button
              onClick={handleSave}
              disabled={saving}
              className="w-full flex items-center justify-center gap-2 py-3 rounded-xl text-sm font-medium transition-all duration-200"
              style={{
                background: saving ? 'rgba(99,102,241,0.3)' : 'rgba(99,102,241,0.9)',
                color: '#fff',
                cursor: saving ? 'not-allowed' : 'pointer',
                boxShadow: saving ? 'none' : '0 4px 24px rgba(99,102,241,0.35)',
              }}
              onMouseEnter={e => !saving && (e.currentTarget.style.background = '#6366f1')}
              onMouseLeave={e => !saving && (e.currentTarget.style.background = 'rgba(99,102,241,0.9)')}
            >
              {saving
                ? <><Loader2 className="w-4 h-4 animate-spin" /> Saving…</>
                : <><Zap className="w-4 h-4" /> Apply Configuration</>
              }
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
