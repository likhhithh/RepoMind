import React from 'react'
import { Sidebar } from '@/components/shared/Sidebar'
import { ChatInterface } from '@/components/chat/ChatInterface'
import { SearchPanel } from '@/components/search/SearchPanel'
import { RepositoryDashboard } from '@/components/dashboard/RepositoryDashboard'
import { useAppStore } from '@/store/useAppStore'
import { cn } from '@/utils/cn'

export function MainLayout() {
  const { activePanel, theme } = useAppStore()

  const panels: Record<string, React.ReactNode> = {
    chat: <ChatInterface />,
    search: <SearchPanel />,
    graph: <GraphPlaceholder />,
    explorer: <RepositoryDashboard />,
    metrics: <MetricsPlaceholder />,
  }

  return (
    <div className={cn('flex h-screen overflow-hidden bg-surface-900', theme)}>
      <Sidebar />
      <main className="flex-1 flex flex-col overflow-hidden">
        {/* Top bar */}
        <header className="flex items-center justify-between px-4 py-3 border-b border-surface-700 bg-surface-900">
          <ActiveRepoIndicator />
          <div className="flex items-center gap-2">
            <HealthIndicator />
          </div>
        </header>

        {/* Main panel */}
        <div className="flex-1 overflow-hidden">
          {panels[activePanel] ?? <ChatInterface />}
        </div>
      </main>
    </div>
  )
}

function ActiveRepoIndicator() {
  const { activeRepository } = useAppStore()
  if (!activeRepository) return <span className="text-sm text-gray-500">No repository selected</span>
  return (
    <div className="flex items-center gap-2">
      <div className={cn('w-2 h-2 rounded-full', {
        'bg-green-400': activeRepository.status === 'ready',
        'bg-yellow-400 animate-pulse': activeRepository.status === 'indexing',
        'bg-red-400': activeRepository.status === 'error',
        'bg-gray-400': activeRepository.status === 'pending',
      })} />
      <span className="text-sm text-gray-300 font-mono">{activeRepository.full_name}</span>
    </div>
  )
}

function HealthIndicator() {
  return (
    <div className="flex items-center gap-1.5 text-xs text-green-400">
      <div className="w-1.5 h-1.5 rounded-full bg-green-400 animate-pulse" />
      <span>API</span>
    </div>
  )
}

function GraphPlaceholder() {
  return (
    <div className="flex flex-col items-center justify-center h-full text-center">
      <p className="text-gray-400">Knowledge Graph visualization</p>
      <p className="text-xs text-gray-600 mt-2">Select a repository and use the graph API to explore</p>
    </div>
  )
}

function MetricsPlaceholder() {
  return (
    <div className="flex flex-col items-center justify-center h-full text-center">
      <p className="text-gray-400">Metrics Dashboard</p>
      <p className="text-xs text-gray-600 mt-2">Prometheus metrics available at /metrics</p>
    </div>
  )
}
