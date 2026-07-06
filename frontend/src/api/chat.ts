import { apiClient } from './client'
import type { APIResponse, SearchResult } from '@/types'

export interface ChatResponse {
  response: string
  conversation_id: string | null
  intent: string
  retrieved_count: number
  sources: Array<{ file: string; name: string; line: number; score: number }>
  agent_used: string
  tokens_used: number
}

export const chatApi = {
  send: async (payload: {
    query: string
    repository_id?: string
    conversation_id?: string
    stream?: boolean
  }): Promise<ChatResponse> => {
    const { data } = await apiClient.post<APIResponse<ChatResponse>>('/chat', payload)
    return data.data!
  },

  search: async (payload: {
    query: string
    repository_id?: string
    language?: string
    chunk_type?: string
    top_k?: number
  }): Promise<SearchResult[]> => {
    const { data } = await apiClient.post<APIResponse<SearchResult[]>>('/chat/search', payload)
    return data.data ?? []
  },

  streamUrl: (query: string, repositoryId?: string): string => {
    const params = new URLSearchParams({ query, stream: 'true' })
    if (repositoryId) params.set('repository_id', repositoryId)
    return `/api/v1/chat?${params}`
  },
}
