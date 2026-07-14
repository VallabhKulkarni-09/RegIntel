import axios from 'axios'
import type { DocumentMeta, DocumentTree, QAResponse } from './types'

const BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1'

const api = axios.create({ baseURL: BASE_URL })

export const documentsApi = {
  list: () =>
    api
      .get<{ documents: DocumentMeta[]; total: number }>('/documents')
      .then((r) => r.data),
  get: (docId: string) =>
    api.get<DocumentMeta>(`/documents/${docId}`).then((r) => r.data),
  upload: (file: File, onProgress?: (pct: number) => void) => {
    const form = new FormData()
    form.append('file', file)
    return api
      .post<{ doc_id: string; filename: string; message: string }>(
        '/documents/upload',
        form,
        {
          onUploadProgress: (e) =>
            onProgress?.(Math.round((e.loaded * 100) / (e.total ?? 1))),
        }
      )
      .then((r) => r.data)
  },
  uploadBatch: (files: File[], onProgress?: (pct: number) => void) => {
    const form = new FormData()
    files.forEach((f) => form.append('files', f))
    return api
      .post('/documents/upload-batch', form, {
        onUploadProgress: (e) =>
          onProgress?.(Math.round((e.loaded * 100) / (e.total ?? 1))),
      })
      .then((r) => r.data)
  },
  delete: (docId: string) =>
    api.delete(`/documents/${docId}`).then((r) => r.data),
}

export const indexingApi = {
  getStatus: (docId: string) =>
    api.get(`/indexing/${docId}/status`).then((r) => r.data),
  getTree: (docId: string) =>
    api.get<DocumentTree>(`/indexing/${docId}/tree`).then((r) => r.data),
  reindex: (docId: string) =>
    api.post(`/indexing/${docId}/reindex`).then((r) => r.data),
}

export const qaApi = {
  ask: (
    docId: string,
    question: string,
    history: { role: string; content: string }[]
  ) =>
    api
      .post<QAResponse>('/qa', {
        doc_id: docId,
        question,
        conversation_history: history,
      })
      .then((r) => r.data),
}

export const configApi = {
  get: () =>
    api
      .get<{
        llm_model: string
        provider: string
        api_key_configured: boolean
        api_base: string | null
      }>('/config')
      .then((r) => r.data),

  update: (payload: {
    llm_model: string
    api_key?: string
    api_base?: string
  }) =>
    api
      .post<{
        llm_model: string
        provider: string
        api_key_configured: boolean
        api_base: string | null
      }>('/config', payload)
      .then((r) => r.data),

  providers: () =>
    api
      .get<{
        providers: Array<{
          id: string
          label: string
          default_model: string
          key_env_var: string | null
          needs_api_key: boolean
        }>
      }>('/config/providers')
      .then((r) => r.data),
}

