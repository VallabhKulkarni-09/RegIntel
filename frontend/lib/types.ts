export type IndexingStatus = 'pending' | 'indexing' | 'complete' | 'failed'

export interface DocumentMeta {
  doc_id: string
  filename: string
  file_size_bytes: number
  page_count: number
  uploaded_at: string
  indexing_status: IndexingStatus
  indexed_at?: string
  progress_percent?: number
  progress_message?: string
  error_message?: string
}

export interface TreeNode {
  node_id: string
  title: string
  start_page: number
  end_page: number
  summary?: string
  children: TreeNode[]
  depth: number
}

export interface DocumentTree {
  doc_id: string
  filename: string
  description?: string
  total_pages: number
  node_count: number
  root_nodes: TreeNode[]
}

export interface Citation {
  node_id: string
  section_title: string
  start_page: number
  end_page: number
  relevance_snippet: string
}

export interface ReasoningStep {
  step_number: number
  action: string
  node_visited: string
}

export interface QAResponse {
  answer: string
  citations: Citation[]
  reasoning_steps: ReasoningStep[]
  confidence: 'HIGH' | 'MEDIUM' | 'LOW'
  tokens_used?: number
}

export interface QAMessage {
  role: 'user' | 'assistant'
  content: string
  response?: QAResponse
  timestamp: string
}
