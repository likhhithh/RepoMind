import { apiClient } from './client'
import type { APIResponse, IngestionJob, Repository } from '@/types'

export const repositoriesApi = {
  list: async (): Promise<Repository[]> => {
    const { data } = await apiClient.get<APIResponse<Repository[]>>('/repositories')
    return data.data ?? []
  },

  get: async (id: string): Promise<Repository> => {
    const { data } = await apiClient.get<APIResponse<Repository>>(`/repositories/${id}`)
    return data.data!
  },

  create: async (payload: {
    full_name: string
    clone_url?: string
    is_local?: boolean
    local_path?: string
  }): Promise<Repository> => {
    const { data } = await apiClient.post<APIResponse<Repository>>('/repositories', payload)
    return data.data!
  },

  delete: async (id: string): Promise<void> => {
    await apiClient.delete(`/repositories/${id}`)
  },

  reindex: async (id: string): Promise<IngestionJob> => {
    const { data } = await apiClient.post<APIResponse<IngestionJob>>(
      `/repositories/${id}/reindex`,
    )
    return data.data!
  },

  getJobs: async (id: string): Promise<IngestionJob[]> => {
    const { data } = await apiClient.get<APIResponse<IngestionJob[]>>(
      `/repositories/${id}/jobs`,
    )
    return data.data ?? []
  },
}
