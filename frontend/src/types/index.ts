export interface Repository {
  id: string
  name: string
  full_name: string
  description: string | null
  url: string | null
  status: 'pending' | 'indexing' | 'ready' | 'error'
  language: string | null
  last_commit_sha: string | null
  last_indexed_at: string | null
  total_files: number
  total_functions: number
  total_classes: number
  size_kb: number
  created_at: string
  updated_at: string
}

export interface IngestionJob {
  id: string
  repository_id: string
  status: 'pending' | 'running' | 'completed' | 'failed'
  job_type: 'full' | 'incremental'
  started_at: string | null
  completed_at: string | null
  error_message: string | null
  files_processed: number
  chunks_created: number
  nodes_created: number
}

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant' | 'system'
  content: string
  timestamp: string
  metadata?: {
    intent?: string
    sources?: ChatSource[]
    agent_used?: string
    tokens_used?: number
  }
}

export interface ChatSource {
  file: string
  name: string
  line: number
  score: number
}

export interface SearchResult {
  chunk_id: string
  file_path: string
  name: string
  qualified_name: string
  language: string
  chunk_type: string
  content: string
  start_line: number
  end_line: number
  score: number
  signature: string
  docstring: string
}

export interface GraphNode {
  id: string
  label: string
  type: 'repository' | 'file' | 'class' | 'function' | 'method' | 'library'
  data: Record<string, unknown>
}

export interface GraphEdge {
  id: string
  source: string
  target: string
  type: string
}

export interface APIResponse<T> {
  success: boolean
  data: T | null
  message: string
  meta: Record<string, unknown>
}
