import React, { useState } from 'react'
import {
  MessageSquare,
  Search,
  GitBranch,
  FolderTree,
  BarChart3,
  Settings,
  Plus,
  ChevronLeft,
  ChevronRight,
  Bot,
  Boxes,
  Trash2,
  RefreshCw,
  CheckCircle2,
  Clock,
  AlertCircle,
  Loader2,
} from 'lucide-react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { repositoriesApi } from '@/api/repositories'
import { useAppStore } from '@/store/useAppStore'
import type { Repository } from '@/types'
import { cn } from '@/utils/cn'

const NAV_ITEMS = [
  { id: 'chat', label: 'Chat', icon: MessageSquare },
  { id: 'search', label: 'Search', icon: Search },
  { id: 'graph', label: 'Graph', icon: GitBranch },
  { id: 'explorer', label: 'Explorer', icon: FolderTree },
  { id: 'metrics', label: 'Metrics', icon: BarChart3 },
] as const

const STATUS_ICON: Record<string, React.ReactNode> = {
  ready: <CheckCircle2 className="w-3 h-3 text-green-400" />,
  indexing: <Loader2 className="w-3 h-3 text-yellow-400 animate-spin" />,
  pending: <Clock className="w-3 h-3 text-gray-400" />,
  error: <AlertCircle className="w-3 h-3 text-red-400" />,
}

export function Sidebar() {
  const { sidebarOpen, setSidebarOpen, activePanel, setActivePanel, activeRepository, setActiveRepository } =
    useAppStore()
  const [showAddRepo, setShowAddRepo] = useState(false)
  const qc = useQueryClient()

  const { data: repos = [], isLoading } = useQuery({
    queryKey: ['repositories'],
    queryFn: repositoriesApi.list,
    refetchInterval: 5000,
  })

  const deleteMutation = useMutation({
    mutationFn: repositoriesApi.delete,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['repositories'] }),
  })

  const reindexMutation = useMutation({
    mutationFn: repositoriesApi.reindex,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['repositories'] }),
  })

  if (!sidebarOpen) {
    return (
      <div className="w-12 bg-surface-900 border-r border-surface-700 flex flex-col items-center py-4 gap-4">
        <button
          onClick={() => setSidebarOpen(true)}
          className="text-gray-400 hover:text-white transition-colors"
        >
          <ChevronRight className="w-5 h-5" />
        </button>
        {NAV_ITEMS.map(({ id, icon: Icon }) => (
          <button
            key={id}
            onClick={() => { setActivePanel(id); setSidebarOpen(true) }}
            className={cn(
              'p-2 rounded-lg transition-colors',
              activePanel === id ? 'text-brand-400 bg-brand-500/10' : 'text-gray-500 hover:text-gray-300',
            )}
          >
            <Icon className="w-4 h-4" />
          </button>
        ))}
      </div>
    )
  }

  return (
    <div className="w-64 bg-surface-900 border-r border-surface-700 flex flex-col h-full">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-4 border-b border-surface-700">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 bg-brand-600 rounded-lg flex items-center justify-center">
            <Bot className="w-4 h-4 text-white" />
          </div>
          <span className="font-bold text-white text-sm">RepoMind</span>
        </div>
        <button
          onClick={() => setSidebarOpen(false)}
          className="text-gray-500 hover:text-gray-300 transition-colors"
        >
          <ChevronLeft className="w-4 h-4" />
        </button>
      </div>

      {/* Navigation */}
      <nav className="px-2 py-3 border-b border-surface-700">
        {NAV_ITEMS.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => setActivePanel(id)}
            className={cn(
              'w-full flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors mb-0.5',
              activePanel === id
                ? 'bg-brand-600/20 text-brand-400 border border-brand-500/20'
                : 'text-gray-400 hover:text-gray-200 hover:bg-surface-800',
            )}
          >
            <Icon className="w-4 h-4" />
            {label}
          </button>
        ))}
      </nav>

      {/* Repositories */}
      <div className="flex-1 overflow-y-auto px-2 py-3">
        <div className="flex items-center justify-between px-2 mb-2">
          <span className="text-xs font-medium text-gray-500 uppercase tracking-wider">
            Repositories
          </span>
          <button
            onClick={() => setShowAddRepo(true)}
            className="text-gray-500 hover:text-brand-400 transition-colors"
          >
            <Plus className="w-3.5 h-3.5" />
          </button>
        </div>

        {isLoading ? (
          <div className="flex justify-center py-4">
            <Loader2 className="w-4 h-4 text-gray-500 animate-spin" />
          </div>
        ) : repos.length === 0 ? (
          <button
            onClick={() => setShowAddRepo(true)}
            className="w-full text-center text-xs text-gray-500 hover:text-gray-300 py-4 border border-dashed border-surface-600 rounded-lg transition-colors"
          >
            + Add repository
          </button>
        ) : (
          <div className="space-y-1">
            {repos.map((repo) => (
              <RepoItem
                key={repo.id}
                repo={repo}
                isActive={activeRepository?.id === repo.id}
                onSelect={() => setActiveRepository(repo)}
                onDelete={() => deleteMutation.mutate(repo.id)}
                onReindex={() => reindexMutation.mutate(repo.id)}
              />
            ))}
          </div>
        )}
      </div>

      {/* Add Repo Modal */}
      {showAddRepo && <AddRepoModal onClose={() => setShowAddRepo(false)} />}

      {/* Bottom settings */}
      <div className="px-2 py-3 border-t border-surface-700">
        <button className="w-full flex items-center gap-3 px-3 py-2 rounded-lg text-sm text-gray-400 hover:text-gray-200 hover:bg-surface-800 transition-colors">
          <Settings className="w-4 h-4" />
          Settings
        </button>
      </div>
    </div>
  )
}

function RepoItem({
  repo,
  isActive,
  onSelect,
  onDelete,
  onReindex,
}: {
  repo: Repository
  isActive: boolean
  onSelect: () => void
  onDelete: () => void
  onReindex: () => void
}) {
  const [showActions, setShowActions] = useState(false)

  return (
    <div
      className={cn(
        'group relative flex items-center gap-2 px-3 py-2 rounded-lg cursor-pointer transition-colors text-sm',
        isActive
          ? 'bg-brand-600/20 text-white border border-brand-500/20'
          : 'text-gray-400 hover:text-gray-200 hover:bg-surface-800',
      )}
      onClick={onSelect}
      onMouseEnter={() => setShowActions(true)}
      onMouseLeave={() => setShowActions(false)}
    >
      <Boxes className="w-3.5 h-3.5 flex-shrink-0" />
      <span className="flex-1 truncate text-xs">{repo.name}</span>
      <span className="flex-shrink-0">{STATUS_ICON[repo.status]}</span>

      {showActions && (
        <div className="absolute right-1 top-1/2 -translate-y-1/2 flex gap-0.5 bg-surface-800 rounded-md border border-surface-600 p-0.5">
          <button
            onClick={(e) => { e.stopPropagation(); onReindex() }}
            className="p-1 hover:text-brand-400 transition-colors"
            title="Reindex"
          >
            <RefreshCw className="w-3 h-3" />
          </button>
          <button
            onClick={(e) => { e.stopPropagation(); onDelete() }}
            className="p-1 hover:text-red-400 transition-colors"
            title="Delete"
          >
            <Trash2 className="w-3 h-3" />
          </button>
        </div>
      )}
    </div>
  )
}

function AddRepoModal({ onClose }: { onClose: () => void }) {
  const [fullName, setFullName] = useState('')
  const [isLocal, setIsLocal] = useState(false)
  const [localPath, setLocalPath] = useState('')
  const qc = useQueryClient()

  const addMutation = useMutation({
    mutationFn: repositoriesApi.create,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['repositories'] })
      onClose()
    },
  })

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    addMutation.mutate({
      full_name: fullName || localPath.split('/').pop() || 'local-repo',
      is_local: isLocal,
      local_path: isLocal ? localPath : undefined,
      clone_url: !isLocal ? `https://github.com/${fullName}.git` : undefined,
    })
  }

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4">
      <div className="bg-surface-800 rounded-xl border border-surface-600 w-full max-w-md p-6">
        <h3 className="text-white font-semibold mb-4">Add Repository</h3>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => setIsLocal(false)}
              className={cn('flex-1 py-2 text-sm rounded-lg border transition-colors', !isLocal ? 'bg-brand-600 text-white border-brand-600' : 'text-gray-400 border-surface-600 hover:border-gray-500')}
            >
              GitHub
            </button>
            <button
              type="button"
              onClick={() => setIsLocal(true)}
              className={cn('flex-1 py-2 text-sm rounded-lg border transition-colors', isLocal ? 'bg-brand-600 text-white border-brand-600' : 'text-gray-400 border-surface-600 hover:border-gray-500')}
            >
              Local
            </button>
          </div>

          {isLocal ? (
            <input
              value={localPath}
              onChange={(e) => setLocalPath(e.target.value)}
              placeholder="/path/to/repository"
              className="w-full bg-surface-700 text-gray-100 placeholder-gray-500 rounded-lg border border-surface-600 px-3 py-2 text-sm outline-none focus:border-brand-500"
              required
            />
          ) : (
            <input
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="owner/repository"
              className="w-full bg-surface-700 text-gray-100 placeholder-gray-500 rounded-lg border border-surface-600 px-3 py-2 text-sm outline-none focus:border-brand-500"
              required
            />
          )}

          <div className="flex gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="flex-1 py-2 text-sm text-gray-400 bg-surface-700 rounded-lg hover:bg-surface-600 transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={addMutation.isPending}
              className="flex-1 py-2 text-sm text-white bg-brand-600 rounded-lg hover:bg-brand-500 disabled:opacity-50 transition-colors"
            >
              {addMutation.isPending ? 'Adding...' : 'Add Repository'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
