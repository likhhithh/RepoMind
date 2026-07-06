import React from 'react'
import {
  Files,
  Code2,
  Boxes,
  CheckCircle2,
  AlertCircle,
  Loader2,
  Clock,
  HardDrive,
  RefreshCw,
  GitBranch,
  Calendar,
} from 'lucide-react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { repositoriesApi } from '@/api/repositories'
import { useAppStore } from '@/store/useAppStore'
import { format } from 'date-fns'
import { cn } from '@/utils/cn'

export function RepositoryDashboard() {
  const { activeRepository } = useAppStore()

  if (!activeRepository) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-center px-8">
        <Boxes className="w-12 h-12 text-gray-600 mb-4" />
        <h3 className="text-lg font-medium text-gray-400 mb-2">No Repository Selected</h3>
        <p className="text-sm text-gray-500">Select a repository from the sidebar to view its details</p>
      </div>
    )
  }

  return <RepoDashboardContent repoId={activeRepository.id} />
}

function RepoDashboardContent({ repoId }: { repoId: string }) {
  const qc = useQueryClient()

  const { data: repo, isLoading } = useQuery({
    queryKey: ['repository', repoId],
    queryFn: () => repositoriesApi.get(repoId),
    refetchInterval: (q) => q.state.data?.status === 'indexing' ? 2000 : 10000,
  })

  const { data: jobs = [] } = useQuery({
    queryKey: ['repository-jobs', repoId],
    queryFn: () => repositoriesApi.getJobs(repoId),
  })

  const reindexMutation = useMutation({
    mutationFn: () => repositoriesApi.reindex(repoId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['repository', repoId] }),
  })

  if (isLoading || !repo) {
    return (
      <div className="flex justify-center items-center h-full">
        <Loader2 className="w-6 h-6 text-brand-400 animate-spin" />
      </div>
    )
  }

  const stats = [
    { label: 'Files', value: repo.total_files.toLocaleString(), icon: Files, color: 'text-blue-400' },
    { label: 'Functions', value: repo.total_functions.toLocaleString(), icon: Code2, color: 'text-green-400' },
    { label: 'Classes', value: repo.total_classes.toLocaleString(), icon: Boxes, color: 'text-purple-400' },
    { label: 'Size', value: `${(repo.size_kb / 1024).toFixed(1)} MB`, icon: HardDrive, color: 'text-orange-400' },
  ]

  return (
    <div className="h-full overflow-y-auto bg-surface-900 p-6 space-y-6">
      {/* Header */}
      <div className="flex items-start justify-between">
        <div>
          <h2 className="text-xl font-bold text-white">{repo.full_name}</h2>
          {repo.description && <p className="text-gray-400 text-sm mt-1">{repo.description}</p>}
          <div className="flex items-center gap-3 mt-2">
            <StatusBadge status={repo.status} />
            {repo.language && (
              <span className="text-xs text-gray-500">{repo.language}</span>
            )}
            {repo.last_indexed_at && (
              <span className="flex items-center gap-1 text-xs text-gray-500">
                <Calendar className="w-3 h-3" />
                Indexed {format(new Date(repo.last_indexed_at), 'MMM d, yyyy')}
              </span>
            )}
          </div>
        </div>
        <button
          onClick={() => reindexMutation.mutate()}
          disabled={reindexMutation.isPending || repo.status === 'indexing'}
          className="flex items-center gap-2 px-3 py-2 bg-surface-800 text-gray-300 rounded-lg border border-surface-600 hover:border-brand-500/50 disabled:opacity-50 transition-all text-sm"
        >
          <RefreshCw className={cn('w-3.5 h-3.5', reindexMutation.isPending && 'animate-spin')} />
          Reindex
        </button>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map(({ label, value, icon: Icon, color }) => (
          <div
            key={label}
            className="bg-surface-800 rounded-xl border border-surface-600 p-4"
          >
            <div className="flex items-center gap-2 mb-2">
              <Icon className={cn('w-4 h-4', color)} />
              <span className="text-xs text-gray-500">{label}</span>
            </div>
            <span className="text-2xl font-bold text-white">{value}</span>
          </div>
        ))}
      </div>

      {/* Recent Jobs */}
      {jobs.length > 0 && (
        <div>
          <h3 className="text-sm font-medium text-gray-300 mb-3">Recent Indexing Jobs</h3>
          <div className="space-y-2">
            {jobs.map((job) => (
              <div
                key={job.id}
                className="bg-surface-800 rounded-lg border border-surface-600 px-4 py-3 flex items-center gap-3"
              >
                <JobStatusIcon status={job.status} />
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="text-sm text-gray-300 capitalize">{job.job_type} index</span>
                    <span
                      className={cn('text-xs px-1.5 py-0.5 rounded-md capitalize', {
                        'bg-green-500/20 text-green-400': job.status === 'completed',
                        'bg-yellow-500/20 text-yellow-400': job.status === 'running',
                        'bg-gray-500/20 text-gray-400': job.status === 'pending',
                        'bg-red-500/20 text-red-400': job.status === 'failed',
                      })}
                    >
                      {job.status}
                    </span>
                  </div>
                  {job.error_message && (
                    <p className="text-xs text-red-400 mt-0.5 truncate">{job.error_message}</p>
                  )}
                  {job.files_processed > 0 && (
                    <p className="text-xs text-gray-500">{job.files_processed} files processed</p>
                  )}
                </div>
                {job.started_at && (
                  <span className="text-xs text-gray-500 flex items-center gap-1">
                    <Clock className="w-3 h-3" />
                    {format(new Date(job.started_at), 'HH:mm')}
                  </span>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

function StatusBadge({ status }: { status: string }) {
  const config = {
    ready: { icon: CheckCircle2, label: 'Ready', class: 'text-green-400 bg-green-500/10 border-green-500/20' },
    indexing: { icon: Loader2, label: 'Indexing', class: 'text-yellow-400 bg-yellow-500/10 border-yellow-500/20' },
    pending: { icon: Clock, label: 'Pending', class: 'text-gray-400 bg-gray-500/10 border-gray-500/20' },
    error: { icon: AlertCircle, label: 'Error', class: 'text-red-400 bg-red-500/10 border-red-500/20' },
  }[status] ?? { icon: Clock, label: status, class: 'text-gray-400 bg-gray-500/10 border-gray-500/20' }

  const Icon = config.icon

  return (
    <span className={cn('flex items-center gap-1.5 text-xs px-2 py-0.5 rounded-full border', config.class)}>
      <Icon className={cn('w-3 h-3', status === 'indexing' && 'animate-spin')} />
      {config.label}
    </span>
  )
}

function JobStatusIcon({ status }: { status: string }) {
  if (status === 'completed') return <CheckCircle2 className="w-4 h-4 text-green-400" />
  if (status === 'running') return <Loader2 className="w-4 h-4 text-yellow-400 animate-spin" />
  if (status === 'failed') return <AlertCircle className="w-4 h-4 text-red-400" />
  return <Clock className="w-4 h-4 text-gray-400" />
}
