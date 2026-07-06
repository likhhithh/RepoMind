import React, { useEffect, useRef, useState } from 'react'
import { Send, Loader2, Bot, User, Code2, FileText, Bug, TestTube2, Wrench } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter'
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism'
import { chatApi } from '@/api/chat'
import { useAppStore } from '@/store/useAppStore'
import type { ChatMessage } from '@/types'
import { cn } from '@/utils/cn'
import { v4 as uuidv4 } from 'uuid'

const INTENT_ICONS: Record<string, React.ReactNode> = {
  find_bugs: <Bug className="w-3 h-3" />,
  generate_docs: <FileText className="w-3 h-3" />,
  generate_tests: <TestTube2 className="w-3 h-3" />,
  suggest_refactoring: <Wrench className="w-3 h-3" />,
  search_code: <Code2 className="w-3 h-3" />,
}

const QUICK_PROMPTS = [
  'What does this repository do?',
  'Find potential bugs in the code',
  'Explain the architecture',
  'Show me the main entry points',
  'Find all API endpoints',
  'Generate documentation for the main module',
]

export function ChatInterface() {
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)

  const { messages, addMessage, activeRepository } = useAppStore()

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleSend = async (text?: string) => {
    const query = (text ?? input).trim()
    if (!query || loading) return

    setInput('')
    setLoading(true)

    const userMsg: ChatMessage = {
      id: uuidv4(),
      role: 'user',
      content: query,
      timestamp: new Date().toISOString(),
    }
    addMessage(userMsg)

    const assistantMsg: ChatMessage = {
      id: uuidv4(),
      role: 'assistant',
      content: '',
      timestamp: new Date().toISOString(),
    }
    addMessage(assistantMsg)

    try {
      const response = await chatApi.send({
        query,
        repository_id: activeRepository?.id,
        stream: false,
      })

      const finalMsg: ChatMessage = {
        ...assistantMsg,
        content: response.response,
        metadata: {
          intent: response.intent,
          sources: response.sources,
          agent_used: response.agent_used,
          tokens_used: response.tokens_used,
        },
      }

      useAppStore.getState().updateLastMessage(finalMsg.content)
      // Update the last message with metadata
      const msgs = useAppStore.getState().messages
      const updated = [...msgs]
      updated[updated.length - 1] = finalMsg
      useAppStore.setState({ messages: updated })

    } catch (err) {
      useAppStore.getState().updateLastMessage(
        '> Error: Failed to get response. Please check your connection and try again.'
      )
    } finally {
      setLoading(false)
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  return (
    <div className="flex flex-col h-full bg-surface-900">
      {/* Messages */}
      <div className="flex-1 overflow-y-auto px-4 py-6 space-y-6">
        {messages.length === 0 ? (
          <WelcomeScreen onPrompt={handleSend} />
        ) : (
          messages.map((msg) => (
            <MessageBubble key={msg.id} message={msg} />
          ))
        )}
        {loading && (
          <div className="flex items-center gap-2 text-gray-400 text-sm pl-4">
            <Loader2 className="w-4 h-4 animate-spin" />
            <span>Analyzing...</span>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input area */}
      <div className="border-t border-surface-700 p-4">
        {!activeRepository && (
          <p className="text-xs text-amber-400 mb-2 text-center">
            Select a repository from the sidebar to enable context-aware answers
          </p>
        )}
        <div className="flex gap-2 items-end bg-surface-800 rounded-xl border border-surface-600 p-3">
          <textarea
            ref={inputRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask about the codebase... (Shift+Enter for new line)"
            className="flex-1 bg-transparent text-gray-100 placeholder-gray-500 resize-none outline-none text-sm leading-relaxed max-h-32"
            rows={1}
            style={{ minHeight: '24px' }}
          />
          <button
            onClick={() => handleSend()}
            disabled={!input.trim() || loading}
            className={cn(
              'p-2 rounded-lg transition-all',
              input.trim() && !loading
                ? 'bg-brand-600 text-white hover:bg-brand-500 active:scale-95'
                : 'bg-surface-700 text-gray-500 cursor-not-allowed',
            )}
          >
            {loading ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Send className="w-4 h-4" />
            )}
          </button>
        </div>
      </div>
    </div>
  )
}

function MessageBubble({ message }: { message: ChatMessage }) {
  const isUser = message.role === 'user'

  return (
    <div className={cn('flex gap-3', isUser ? 'flex-row-reverse' : 'flex-row')}>
      <div
        className={cn(
          'w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 mt-1',
          isUser ? 'bg-brand-600' : 'bg-surface-700 border border-surface-600',
        )}
      >
        {isUser ? (
          <User className="w-4 h-4 text-white" />
        ) : (
          <Bot className="w-4 h-4 text-brand-400" />
        )}
      </div>

      <div className={cn('max-w-[80%] space-y-2', isUser ? 'items-end' : 'items-start')}>
        <div
          className={cn(
            'rounded-xl px-4 py-3 text-sm',
            isUser
              ? 'bg-brand-600 text-white rounded-tr-none'
              : 'bg-surface-800 text-gray-100 border border-surface-600 rounded-tl-none',
          )}
        >
          {isUser ? (
            <p className="whitespace-pre-wrap">{message.content}</p>
          ) : (
            <MarkdownContent content={message.content} />
          )}
        </div>

        {message.metadata?.sources && message.metadata.sources.length > 0 && (
          <SourcesList sources={message.metadata.sources} />
        )}

        {message.metadata?.intent && (
          <div className="flex items-center gap-1.5 text-xs text-gray-500">
            {INTENT_ICONS[message.metadata.intent]}
            <span className="capitalize">{message.metadata.intent.replace(/_/g, ' ')}</span>
            {message.metadata.agent_used && (
              <>
                <span>·</span>
                <span>{message.metadata.agent_used}</span>
              </>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

function MarkdownContent({ content }: { content: string }) {
  return (
    <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      components={{
        code({ node, className, children, ...props }: any) {
          const match = /language-(\w+)/.exec(className || '')
          const isInline = !match
          return isInline ? (
            <code className="bg-surface-700 text-brand-300 px-1 py-0.5 rounded text-xs font-mono" {...props}>
              {children}
            </code>
          ) : (
            <SyntaxHighlighter
              style={oneDark as any}
              language={match[1]}
              PreTag="div"
              className="!mt-2 !mb-2 !rounded-lg text-xs"
            >
              {String(children).replace(/\n$/, '')}
            </SyntaxHighlighter>
          )
        },
        p({ children }) {
          return <p className="mb-2 last:mb-0 leading-relaxed">{children}</p>
        },
        h1({ children }) {
          return <h1 className="text-lg font-bold mb-2 text-white">{children}</h1>
        },
        h2({ children }) {
          return <h2 className="text-base font-semibold mb-1.5 text-white">{children}</h2>
        },
        h3({ children }) {
          return <h3 className="text-sm font-semibold mb-1 text-gray-200">{children}</h3>
        },
        ul({ children }) {
          return <ul className="list-disc list-inside space-y-0.5 mb-2">{children}</ul>
        },
        ol({ children }) {
          return <ol className="list-decimal list-inside space-y-0.5 mb-2">{children}</ol>
        },
        li({ children }) {
          return <li className="text-sm">{children}</li>
        },
        blockquote({ children }) {
          return (
            <blockquote className="border-l-2 border-brand-500 pl-3 text-gray-400 italic my-2">
              {children}
            </blockquote>
          )
        },
      }}
    >
      {content}
    </ReactMarkdown>
  )
}

function SourcesList({ sources }: { sources: Array<{ file: string; name: string; line: number; score: number }> }) {
  return (
    <div className="flex flex-wrap gap-1.5">
      {sources.map((s, i) => (
        <span
          key={i}
          className="text-xs bg-surface-700 text-gray-400 px-2 py-0.5 rounded-md border border-surface-600 font-mono"
          title={`${s.file}:${s.line} — score: ${s.score.toFixed(2)}`}
        >
          {s.name || s.file.split('/').pop()}:{s.line}
        </span>
      ))}
    </div>
  )
}

function WelcomeScreen({ onPrompt }: { onPrompt: (text: string) => void }) {
  return (
    <div className="flex flex-col items-center justify-center h-full min-h-[400px] text-center px-8">
      <div className="w-16 h-16 bg-brand-600/20 rounded-2xl flex items-center justify-center mb-6 border border-brand-500/30">
        <Bot className="w-8 h-8 text-brand-400" />
      </div>
      <h2 className="text-2xl font-bold text-white mb-2">RepoMind AI</h2>
      <p className="text-gray-400 mb-8 max-w-md">
        Ask anything about your codebase. I can explain code, find bugs, generate documentation,
        write tests, and much more.
      </p>
      <div className="grid grid-cols-2 gap-2 w-full max-w-lg">
        {QUICK_PROMPTS.map((prompt) => (
          <button
            key={prompt}
            onClick={() => onPrompt(prompt)}
            className="text-left text-xs text-gray-300 bg-surface-800 hover:bg-surface-700 border border-surface-600 hover:border-brand-500/50 rounded-lg px-3 py-2.5 transition-all"
          >
            {prompt}
          </button>
        ))}
      </div>
    </div>
  )
}
