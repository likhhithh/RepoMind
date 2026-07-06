import React, { useState } from 'react'
import { Search, Code2, FileCode, Filter, Loader2, ChevronDown, ChevronUp } from 'lucide-react'
import { useMutation } from '@tanstack/react-query'
import { chatApi } from '@/api/chat'
import { useAppStore } from '@/store/useAppStore'
import type { SearchResult } from '@/types'
import { cn } from '@/utils/cn'

const LANGUAGES = ['python', 'typescript', 'javascript', 'go', 'rust', 'java', 'cpp']
const CHUNK_TYPES = ['function', 'class', 'method', 'interface', 'enum']

const LANG_COLORS: Record<string, string> = {
  python: 'bg-blue-500/20 text-blue-400',
  typescript: 'bg-sky-500/20 text-sky-400',
  javascript: 'bg-yellow-500/20 text-yellow-400',
  go: 'bg-cyan-500/20 text-cyan-400',
  rust: 'bg-orange-500/20 text-orange-400',
  java: 'bg-red-500/20 text-red-400',
  cpp: 'bg-purple-500/20 text-purple-400',
}

export function SearchPanel() {
  const [query, setQuery] = useState('')
  const [language, setLanguage] = useState('')
  const [chunkType, setChunkType] = useState('')
  const [showFilters, setShowFilters] = useState(false)
  const [expandedResult, setExpandedResult] = useState<string | null>(null)

  const { activeRepository } = useAppStore()

  const searchMutation = useMutation({
    mutationFn: chatApi.search,
  })

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault()
    if (!query.trim()) return
    searchMutation.mutate({
      query: query.trim(),
      repository_id: activeRepository?.id,
      language: language || undefined,
      chunk_type: chunkType || undefined,
      top_k: 15,
    })
  }

  return (
    <div className="flex flex-col h-full bg-surface-900">
      {/* Search Form */}
      <div className="border-b border-surface-700 p-4 space-y-3">
        <form onSubmit={handleSearch} className="flex gap-2">
          <div className="flex-1 relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-500" />
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search functions, classes, methods..."
              className="w-full bg-surface-800 text-gray-100 placeholder-gray-500 rounded-lg border border-surface-600 pl-9 pr-3 py-2.5 text-sm outline-none focus:border-brand-500 transition-colors"
            />
          </div>
          <button
            type="button"
            onClick={() => setShowFilters(!showFilters)}
            className={cn(
              'px-3 py-2.5 rounded-lg border text-sm flex items-center gap-1.5 transition-colors',
              showFilters
                ? 'bg-brand-600/20 text-brand-400 border-brand-500/40'
                : 'bg-surface-800 text-gray-400 border-surface-600 hover:border-gray-500',
            )}
          >
            <Filter className="w-3.5 h-3.5" />
          </button>
          <button
            type="submit"
            disabled={!query.trim() || searchMutation.isPending}
            className="px-4 py-2.5 bg-brand-600 text-white rounded-lg text-sm disabled:opacity-50 hover:bg-brand-500 transition-colors"
          >
            {searchMutation.isPending ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Search'}
          </button>
        </form>

        {showFilters && (
          <div className="flex gap-3 animate-fade-in">
            <div className="flex-1">
              <label className="text-xs text-gray-500 mb-1 block">Language</label>
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
                className="w-full bg-surface-800 text-gray-300 rounded-lg border border-surface-600 px-3 py-2 text-sm outline-none focus:border-brand-500"
              >
                <option value="">All languages</option>
                {LANGUAGES.map((l) => <option key={l} value={l}>{l}</option>)}
              </select>
            </div>
            <div className="flex-1">
              <label className="text-xs text-gray-500 mb-1 block">Type</label>
              <select
                value={chunkType}
                onChange={(e) => setChunkType(e.target.value)}
                className="w-full bg-surface-800 text-gray-300 rounded-lg border border-surface-600 px-3 py-2 text-sm outline-none focus:border-brand-500"
              >
                <option value="">All types</option>
                {CHUNK_TYPES.map((t) => <option key={t} value={t}>{t}</option>)}
              </select>
            </div>
          </div>
        )}
      </div>

      {/* Results */}
      <div className="flex-1 overflow-y-auto p-4 space-y-3">
        {searchMutation.isPending && (
          <div className="flex flex-col items-center justify-center py-12 gap-3">
            <Loader2 className="w-6 h-6 text-brand-400 animate-spin" />
            <p className="text-sm text-gray-400">Searching with hybrid retrieval...</p>
          </div>
        )}

        {searchMutation.data && searchMutation.data.length === 0 && (
          <div className="flex flex-col items-center justify-center py-12 text-center">
            <Search className="w-8 h-8 text-gray-600 mb-3" />
            <p className="text-gray-400 text-sm">No results found for "{query}"</p>
          </div>
        )}

        {searchMutation.data?.map((result) => (
          <SearchResultCard
            key={result.chunk_id}
            result={result}
            isExpanded={expandedResult === result.chunk_id}
            onToggle={() =>
              setExpandedResult(expandedResult === result.chunk_id ? null : result.chunk_id)
            }
          />
        ))}
      </div>
    </div>
  )
}

function SearchResultCard({
  result,
  isExpanded,
  onToggle,
}: {
  result: SearchResult
  isExpanded: boolean
  onToggle: () => void
}) {
  return (
    <div className="bg-surface-800 rounded-xl border border-surface-600 overflow-hidden hover:border-surface-500 transition-colors">
      <div
        className="px-4 py-3 cursor-pointer flex items-start gap-3"
        onClick={onToggle}
      >
        <FileCode className="w-4 h-4 text-gray-500 mt-0.5 flex-shrink-0" />
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1 flex-wrap">
            <span className="text-white text-sm font-medium font-mono">{result.name}</span>
            <span
              className={cn(
                'text-xs px-1.5 py-0.5 rounded-md',
                LANG_COLORS[result.language] ?? 'bg-gray-500/20 text-gray-400',
              )}
            >
              {result.language}
            </span>
            <span className="text-xs bg-surface-700 text-gray-500 px-1.5 py-0.5 rounded-md border border-surface-600">
              {result.chunk_type}
            </span>
            <span className="text-xs text-green-400 ml-auto">
              {(result.score * 100).toFixed(0)}%
            </span>
          </div>
          <p className="text-xs text-gray-400 font-mono truncate">
            {result.file_path}:{result.start_line}
          </p>
          {result.signature && (
            <p className="text-xs text-gray-500 mt-0.5 font-mono truncate">{result.signature}</p>
          )}
        </div>
        {isExpanded ? (
          <ChevronUp className="w-4 h-4 text-gray-500 flex-shrink-0" />
        ) : (
          <ChevronDown className="w-4 h-4 text-gray-500 flex-shrink-0" />
        )}
      </div>

      {isExpanded && (
        <div className="border-t border-surface-700">
          {result.docstring && (
            <div className="px-4 py-3 border-b border-surface-700">
              <p className="text-xs text-gray-400 italic">{result.docstring}</p>
            </div>
          )}
          <div className="overflow-x-auto">
            <pre className="text-xs text-gray-300 p-4 font-mono leading-relaxed">{result.content}</pre>
          </div>
        </div>
      )}
    </div>
  )
}
