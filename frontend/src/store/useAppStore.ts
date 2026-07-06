import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import type { ChatMessage, Repository } from '@/types'

interface AppState {
  // Theme
  theme: 'dark' | 'light'
  toggleTheme: () => void

  // Active repository
  activeRepository: Repository | null
  setActiveRepository: (repo: Repository | null) => void

  // Chat
  messages: ChatMessage[]
  addMessage: (msg: ChatMessage) => void
  clearMessages: () => void
  updateLastMessage: (content: string) => void

  // UI state
  sidebarOpen: boolean
  setSidebarOpen: (open: boolean) => void
  activePanel: 'chat' | 'search' | 'graph' | 'explorer' | 'metrics'
  setActivePanel: (panel: AppState['activePanel']) => void
}

export const useAppStore = create<AppState>()(
  persist(
    (set, get) => ({
      theme: 'dark',
      toggleTheme: () => set((s) => ({ theme: s.theme === 'dark' ? 'light' : 'dark' })),

      activeRepository: null,
      setActiveRepository: (repo) => set({ activeRepository: repo, messages: [] }),

      messages: [],
      addMessage: (msg) => set((s) => ({ messages: [...s.messages, msg] })),
      clearMessages: () => set({ messages: [] }),
      updateLastMessage: (content) =>
        set((s) => {
          const msgs = [...s.messages]
          if (msgs.length > 0) {
            msgs[msgs.length - 1] = { ...msgs[msgs.length - 1], content }
          }
          return { messages: msgs }
        }),

      sidebarOpen: true,
      setSidebarOpen: (open) => set({ sidebarOpen: open }),

      activePanel: 'chat',
      setActivePanel: (panel) => set({ activePanel: panel }),
    }),
    {
      name: 'repomind-state',
      partialize: (s) => ({ theme: s.theme, activeRepository: s.activeRepository }),
    },
  ),
)
