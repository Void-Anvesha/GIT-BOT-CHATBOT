import { useEffect, useMemo, useRef, useState } from 'react'
import { Bot, ChevronDown, ChevronRight, FolderOpen, History, MessageSquare, Moon, Plus, Send, Sparkles, Sun } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter'
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism'

// Vite proxies this path in development, preventing browser CORS failures.
// Set VITE_API_URL to an absolute public API URL when deploying separately.
const BASE_URL = import.meta.env.VITE_API_URL ?? '/api'

async function ensureSuccessfulResponse(response) {
  if (response.ok) return response

  let message = `Request failed (${response.status})`
  // A Response body can only be read once. Read its text first, then parse it
  // if the API returned FastAPI's JSON error format.
  const rawBody = await response.text()
  try {
    const body = JSON.parse(rawBody)
    message = body.detail || body.message || message
  } catch {
    message = rawBody || message
  }
  throw new Error(message)
}

const repoHistory = []

const initialMessages = []

function Sidebar({ repos, activeRepo, onSelectRepo, onNewRepo }) {
  return (
    <aside className="hidden w-80 flex-col border-r border-slate-800 bg-slate-950/80 lg:flex">
      <div className="border-b border-slate-800 p-5">
        <div className="flex items-center gap-2 text-sm font-semibold text-slate-100">
          <Sparkles className="h-4 w-4 text-blue-400" />
          GitBot
        </div>
        <p className="mt-2 text-sm text-slate-400">RAG-based repo intelligence</p>
      </div>

      <div className="flex-1 overflow-y-auto p-4">
        <button
          onClick={onNewRepo}
          className="mb-4 flex w-full items-center justify-center gap-2 rounded-lg border border-slate-700 bg-slate-900/80 px-3 py-2 text-sm text-slate-300 transition hover:border-blue-400 hover:text-white"
        >
          <Plus className="h-4 w-4" />
          New Repo
        </button>

        <div className="mb-4">
          <div className="mb-2 flex items-center gap-2 text-xs uppercase tracking-[0.2em] text-slate-500">
            <History className="h-3.5 w-3.5" />
            Recent Repos
          </div>
          <div className="space-y-2">
            {repos.length ? repos.map((repo) => (
              <button
                key={repo.id}
                onClick={() => onSelectRepo(repo)}
                className={`w-full rounded-lg border px-3 py-3 text-left transition ${activeRepo?.id === repo.id ? 'border-blue-500/50 bg-slate-900' : 'border-slate-800 bg-slate-950/60 hover:border-slate-700'}`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="truncate text-sm font-medium text-slate-100">{repo.name}</span>
                  <span className={`rounded-full px-2 py-0.5 text-[10px] uppercase ${repo.status === 'Ready' ? 'bg-emerald-500/10 text-emerald-400' : repo.status === 'Indexing' ? 'bg-amber-500/10 text-amber-400' : 'bg-rose-500/10 text-rose-400'}`}>
                    {repo.status}
                  </span>
                </div>
                <div className="mt-2 flex items-center gap-3 text-xs text-slate-500">
                  <span>{repo.files} files</span>
                  <span>•</span>
                  <span>{repo.lastIndexed}</span>
                </div>
              </button>
            )) : <p className="px-2 py-2 text-sm text-slate-500">Your analyzed repositories will appear here.</p>}
          </div>
        </div>

        <div>
          <div className="mb-2 text-xs uppercase tracking-[0.2em] text-slate-500">Files</div>
          {activeRepo?.tree?.length ? <FileTree tree={activeRepo.tree} /> : <p className="px-2 text-sm text-slate-500">{activeRepo?.status === 'Indexing' ? 'Building the file list…' : 'Select a repository to view its files.'}</p>}
          {activeRepo?.treeTruncated ? <p className="mt-2 px-2 text-xs text-slate-500">Showing the first 2,000 files.</p> : null}
        </div>
      </div>
    </aside>
  )
}

function FileTree({ tree }) {
  return (
    <div className="space-y-1">
      {tree.map((item, index) => (
        <FileTreeNode key={`${item.type}-${item.name}-${index}`} item={item} />
      ))}
    </div>
  )
}

function FileTreeNode({ item }) {
  const [open, setOpen] = useState(true)
  const isFolder = item.type === 'folder'

  return (
    <div>
      <button
        type="button"
        onClick={() => isFolder && setOpen((value) => !value)}
        className="flex w-full items-center gap-2 rounded px-2 py-1 text-left text-sm text-slate-400 hover:bg-slate-900 hover:text-slate-100"
      >
        {isFolder ? (open ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />) : <FolderOpen className="h-3.5 w-3.5" />}
        <span className="truncate">{item.name}</span>
      </button>
      {isFolder && open && item.children?.length ? <div className="ml-4 border-l border-slate-800 pl-3"><FileTree tree={item.children} /></div> : null}
    </div>
  )
}

function UploadForm({ onAnalyze, onBackToUpload }) {
  const [mode, setMode] = useState('link')
  const [link, setLink] = useState('')
  const [dragging, setDragging] = useState(false)
  const [selectedFolder, setSelectedFolder] = useState('')
  const [selectedFiles, setSelectedFiles] = useState([])
  const folderInputRef = useRef(null)

  const handleSubmit = (e) => {
    e.preventDefault()
    onAnalyze({ link, mode, folder: selectedFolder, files: selectedFiles })
  }

  const handleFolderSelect = (event) => {
    const files = Array.from(event.target.files || [])
    if (!files.length) return
    const path = files[0].webkitRelativePath || files[0].name
    const folder = path.split('/')[0]
    setSelectedFolder(folder)
    setSelectedFiles(files)
  }

  const openFolderPicker = () => {
    folderInputRef.current?.click()
  }

  return (
    <div className="surface-card mx-auto flex w-full max-w-5xl flex-col rounded-2xl border border-slate-800 bg-slate-900/70 p-6 shadow-2xl shadow-black/30">
      <div className="mb-8 flex items-start justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 text-sm font-semibold text-blue-400">
            <Sparkles className="h-4 w-4" />
            GitBot
          </div>
          <h1 className="mt-3 text-3xl font-semibold text-slate-100">Ask grounded questions about any GitHub repository.</h1>
          <p className="mt-3 max-w-2xl text-sm text-slate-400">Upload a repository folder or provide a public GitHub link and explore the codebase with retrieval-augmented answers.</p>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-[1.1fr_0.9fr]">
        <div className="surface-card panel-blue rounded-2xl border border-slate-800 bg-slate-950/70 p-5">
          <div className="tab-list mb-4 flex rounded-lg border border-slate-800 p-1">
            <button onClick={() => setMode('link')} className={`tab-button flex-1 rounded-md px-3 py-2 text-sm ${mode === 'link' ? 'is-active bg-blue-500/10 text-blue-400' : 'text-slate-400'}`}>GitHub Repo Link</button>
            <button onClick={() => setMode('folder')} className={`tab-button flex-1 rounded-md px-3 py-2 text-sm ${mode === 'folder' ? 'is-active bg-blue-500/10 text-blue-400' : 'text-slate-400'}`}>Upload Folder</button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === 'link' ? (
              <div>
                <label className="mb-2 block text-sm text-slate-400">Repository URL</label>
                <input value={link} onChange={(e) => setLink(e.target.value)} className="w-full rounded-lg border border-slate-700 bg-slate-900 px-3 py-3 font-mono text-sm text-slate-200 outline-none ring-0" placeholder="https://github.com/owner/repo" />
              </div>
            ) : (
              <div>
                <div
                  onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
                  onDragLeave={() => setDragging(false)}
                  onDrop={(e) => {
                    e.preventDefault()
                    setDragging(false)
                    const files = Array.from(e.dataTransfer.files || [])
                    if (!files.length) return
                    const path = files[0].webkitRelativePath || files[0].name
                    const folder = path.split('/')[0]
                    setSelectedFolder(folder)
                    setSelectedFiles(files)
                    onAnalyze({ mode, files, folder })
                  }}
                  className={`rounded-xl border-2 border-dashed px-6 py-10 text-center transition ${dragging ? 'border-blue-400 bg-blue-500/10' : 'border-slate-700 bg-slate-900/60'}`}
                >
                  <FolderOpen className="mx-auto h-8 w-8 text-slate-500" />
                  <p className="mt-3 text-sm text-slate-300">Drag and drop a repository folder here</p>
                  <p className="mt-1 text-xs text-slate-500">or choose a folder to analyze</p>
                </div>
                <div className="mt-4 flex items-center gap-3">
                  <button type="button" onClick={openFolderPicker} className="inline-flex items-center rounded-lg bg-slate-800 px-4 py-3 text-sm text-slate-200 transition hover:bg-slate-700">
                    <FolderOpen className="mr-2 h-4 w-4" />
                    Browse folder
                  </button>
                  <span className="truncate text-sm text-slate-400">{selectedFolder || 'No folder selected'}</span>
                </div>
                <input ref={folderInputRef} type="file" webkitdirectory="true" directory="true" className="hidden" onChange={handleFolderSelect} />
              </div>
            )}

            <button type="submit" className="w-full rounded-lg bg-blue-500 px-4 py-3 text-sm font-medium text-white transition hover:bg-blue-400">
              Analyze repository
            </button>
          </form>
        </div>

        <GitHubHelpChat />
      </div>
    </div>
  )
}

function GitHubHelpChat() {
  const [messages, setMessages] = useState([])
  const [question, setQuestion] = useState('')
  const [loading, setLoading] = useState(false)

  const sendQuestion = async (event) => {
    event.preventDefault()
    const text = question.trim()
    if (!text || loading) return

    setMessages((previous) => [...previous, { id: Date.now(), role: 'user', content: text }])
    setQuestion('')
    setLoading(true)
    try {
      const response = await fetch(`${BASE_URL}/github-help`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: text })
      })
      await ensureSuccessfulResponse(response)
      const data = await response.json()
      setMessages((previous) => [...previous, { id: Date.now() + 1, role: 'assistant', content: data.answer || 'No answer was returned.' }])
    } catch (error) {
      setMessages((previous) => [...previous, { id: Date.now() + 1, role: 'assistant', content: `Unable to get GitHub help: ${error.message}` }])
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="surface-card panel-purple flex min-h-[480px] flex-col rounded-2xl border border-slate-800 bg-slate-950/70 p-5">
      <div className="mb-4 flex items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2 text-sm font-medium text-blue-400"><Bot className="h-4 w-4" /> GitHub command help</div>
          <p className="mt-2 text-sm text-slate-400">Ask about commands, pull requests, authentication, merge conflicts, or paste an error.</p>
        </div>
        <button type="button" onClick={() => { setMessages([]); setQuestion('') }} className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-slate-300 transition hover:border-blue-400 hover:text-white">Clear</button>
      </div>
      <div className="flex-1 space-y-3 overflow-y-auto pr-1">
        {messages.length ? messages.map((message) => <MessageBubble key={message.id} message={message} />) : (
          <div className="empty-guide rounded-xl p-4">
            <p className="text-sm text-slate-500">Enter a Git command or error below to get guidance.</p>
            <ol className="mt-4 space-y-3 text-sm text-slate-400">
              <li><strong>1. Paste</strong> the command or exact error.</li>
              <li><strong>2. Send</strong> it for a safe explanation.</li>
              <li><strong>3. Apply</strong> the suggested fix after reviewing it.</li>
            </ol>
            <div className="mt-5 flex flex-wrap gap-2">
              {['Explain a Git command', 'Resolve a merge conflict', 'Fix authentication'].map((prompt) => (
                <button key={prompt} type="button" onClick={() => setQuestion(prompt)} className="prompt-chip rounded-full px-3 py-1.5 text-xs">{prompt}</button>
              ))}
            </div>
          </div>
        )}
        {loading ? <div className="rounded-2xl border border-slate-800 bg-slate-900/80 px-4 py-3 text-sm text-slate-400">Checking…</div> : null}
      </div>
      <form onSubmit={sendQuestion} className="mt-4 flex gap-2 border-t border-slate-800 pt-4">
        <input value={question} onChange={(event) => setQuestion(event.target.value)} placeholder="Enter a Git command or paste an error" className="min-w-0 flex-1 rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-slate-200 outline-none focus:border-blue-400" />
        <button disabled={loading} className="rounded-lg bg-blue-500 px-3 text-white hover:bg-blue-400 disabled:opacity-60" aria-label="Ask GitHub helper"><Send className="h-4 w-4" /></button>
      </form>
    </div>
  )
}

function MessageBubble({ message }) {
  return (
    <div className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}>
      <div className={`${message.role === 'user' ? 'max-w-[85%] bg-blue-500 text-white' : 'w-full max-w-4xl border border-slate-800 bg-slate-900/80 text-slate-200'} rounded-2xl px-5 py-4 sm:px-6 sm:py-5`}>
        {message.role === 'assistant' ? (
          <div className="chat-markdown">
            <ReactMarkdown
              remarkPlugins={[remarkGfm]}
              components={{
                code({ inline, className, children, ...props }) {
                  const match = /language-(\w+)/.exec(className || '')
                  return !inline && match ? (
                    <SyntaxHighlighter style={oneDark} language={match[1]} PreTag="div">{String(children).replace(/\n$/, '')}</SyntaxHighlighter>
                  ) : (
                    <code className="rounded bg-slate-800 px-1 py-0.5 text-[0.9em]" {...props}>{children}</code>
                  )
                }
              }}
            >
              {message.content}
            </ReactMarkdown>
            {message.sources?.length ? <SourcePanel sources={message.sources} /> : null}
          </div>
        ) : (
          <div className="text-sm">{message.content}</div>
        )}
      </div>
    </div>
  )
}

function SourcePanel({ sources }) {
  const [open, setOpen] = useState(true)
  return (
    <div className="mt-4 rounded-lg border border-slate-800 bg-slate-950/70 p-3">
      <button onClick={() => setOpen((v) => !v)} className="flex w-full items-center justify-between text-sm text-slate-300">
        <span>Sources</span>
        {open ? <ChevronDown className="h-4 w-4" /> : <ChevronRight className="h-4 w-4" />}
      </button>
      {open ? <div className="mt-3 space-y-2">
        {sources.map((source, idx) => (
          <div key={idx} className="rounded-lg border border-slate-800 bg-slate-900/60 p-3">
            <div className="text-sm font-medium text-slate-100">{source.filename}</div>
            <div className="mt-1 text-xs text-slate-500">Line {source.lineStart}-{source.lineEnd}</div>
            <pre className="mt-2 overflow-x-auto whitespace-pre-wrap text-xs text-slate-400">{source.snippet}</pre>
          </div>
        ))}
      </div> : null}
    </div>
  )
}

function RepoCard({ repo, active, onSelect }) {
  return (
    <button onClick={() => onSelect(repo)} className={`rounded-2xl border p-4 text-left transition ${active ? 'border-blue-500/50 bg-slate-900' : 'border-slate-800 bg-slate-950/70 hover:border-slate-700'}`}>
      <div className="flex items-center justify-between gap-2">
        <div className="text-sm font-medium text-slate-100">{repo.name}</div>
        <span className={`rounded-full px-2 py-0.5 text-[10px] uppercase ${repo.status === 'Ready' ? 'bg-emerald-500/10 text-emerald-400' : repo.status === 'Indexing' ? 'bg-amber-500/10 text-amber-400' : 'bg-rose-500/10 text-rose-400'}`}>{repo.status}</span>
      </div>
      <div className="mt-3 flex items-center gap-3 text-xs text-slate-500">
        <span>{repo.files} files</span>
        <span>•</span>
        <span>{repo.lastIndexed}</span>
      </div>
    </button>
  )
}

function ThemeToggle({ theme, onToggle }) {
  const isLight = theme === 'light'
  return (
    <button type="button" onClick={onToggle} aria-pressed={isLight} className={`theme-toggle inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-sm font-medium transition ${isLight ? 'is-light border-blue-400 bg-blue-500/10 text-blue-400' : 'border-slate-700 text-slate-300 hover:border-blue-400 hover:text-white'}`} aria-label={`Switch to ${isLight ? 'dark' : 'light'} mode`}>
      {isLight ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
      <span>{isLight ? 'Dark mode' : 'Light mode'}</span>
    </button>
  )
}

function App() {
  const [repo, setRepo] = useState(null)
  const [messages, setMessages] = useState(initialMessages)
  const [input, setInput] = useState('')
  const [isTyping, setIsTyping] = useState(false)
  const [showUpload, setShowUpload] = useState(true)
  const [repos, setRepos] = useState(repoHistory)
  const [theme, setTheme] = useState(() => localStorage.getItem('theme') || 'dark')

  const activeRepo = useMemo(() => repo || repos[0], [repo, repos])

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    localStorage.setItem('theme', theme)
  }, [theme])

  useEffect(() => {
    if (!repo) return
    setMessages([])
  }, [repo])

  const handleAnalyze = async ({ link, mode, files, folder }) => {
    const repoName = mode === 'folder' ? folder || 'Local Repo' : link ? link.split('/').slice(-2).join('/') : 'Local Repo'
    setShowUpload(false)
    setRepo({ id: Date.now(), name: repoName, lastIndexed: 'Indexing…', files: 0, status: 'Indexing' })
    setRepos((prev) => [{ id: Date.now(), name: repoName, lastIndexed: 'Indexing…', files: 0, status: 'Indexing' }, ...prev].slice(0, 4))
    setMessages([
      {
        id: 1,
        role: 'assistant',
        content: `Indexing ${repoName}. Please wait...`,
        sources: []
      }
    ])

    try {
      let result
      if (mode === 'link') {
        const response = await fetch(`${BASE_URL}/build-index`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ source_type: 'github', repo_url: link })
        })
        await ensureSuccessfulResponse(response)
        result = await response.json()
      } else {
        if (!files || !files.length) {
          throw new Error('Please select a folder first.')
        }
        const formData = new FormData()
        files.forEach((file) => {
          formData.append('files', file, file.webkitRelativePath || file.name)
        })
        const response = await fetch(`${BASE_URL}/upload-repo`, {
          method: 'POST',
          body: formData
        })
        await ensureSuccessfulResponse(response)
        result = await response.json()
      }

      setRepo({ id: Date.now(), name: repoName, lastIndexed: 'just now', files: files?.length || 128, status: 'Ready' })
      setRepos((prev) => [{ id: Date.now(), name: repoName, lastIndexed: 'just now', files: files?.length || 128, status: 'Ready' }, ...prev].slice(0, 4))
      const readyRepo = {
        id: Date.now(),
        name: repoName,
        lastIndexed: 'just now',
        files: result?.file_count ?? files?.length ?? 0,
        status: 'Ready',
        tree: result?.tree ?? [],
        treeTruncated: result?.tree_truncated ?? false
      }
      setRepo(readyRepo)
      setRepos((prev) => [readyRepo, ...prev.filter((item) => item.name !== repoName)].slice(0, 4))
      setMessages([])
    } catch (error) {
      setMessages([
        {
          id: 1,
          role: 'assistant',
          content: `Indexing failed: ${error.message}`,
          sources: []
        }
      ])
      setRepo(null)
    }
  }

  const handleSend = async () => {
    if (!input.trim() || isTyping) return

    const userMessage = { id: Date.now(), role: 'user', content: input.trim() }
    setMessages((prev) => [...prev, userMessage])
    setInput('')
    setIsTyping(true)

    try {
      const response = await fetch(`${BASE_URL}/ask`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          question: input.trim(),
          history: messages.slice(-6).map(({ role, content }) => ({ role, content }))
        })
      })

      await ensureSuccessfulResponse(response)

      const data = await response.json()
      const reply = {
        id: Date.now() + 1,
        role: 'assistant',
        content: data.answer || 'No answer returned from backend.',
        sources: []
      }
      setMessages((prev) => [...prev, reply])
    } catch (error) {
      setMessages((prev) => [...prev, { id: Date.now() + 1, role: 'assistant', content: `Error: ${error.message}`, sources: [] }])
    } finally {
      setIsTyping(false)
    }
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      {showUpload ? (
        <div className={`flex min-h-screen items-center justify-center p-4 ${theme === 'light' ? 'bg-slate-100' : 'bg-[radial-gradient(circle_at_top_left,_rgba(59,130,246,0.15),_transparent_50%)]'}`}>
          <div className="relative w-full"><div className="fixed right-4 top-4 z-50 sm:right-6 sm:top-6"><ThemeToggle theme={theme} onToggle={() => setTheme(theme === 'light' ? 'dark' : 'light')} /></div><UploadForm onAnalyze={handleAnalyze} onBackToUpload={() => setShowUpload(true)} /></div>
        </div>
      ) : (
        <div className="flex h-screen flex-col overflow-hidden lg:flex-row">
          <Sidebar repos={repos} activeRepo={activeRepo} onSelectRepo={(selected) => { setRepo(selected); setShowUpload(false) }} onNewRepo={() => setShowUpload(true)} />
          <main className="flex flex-1 flex-col bg-slate-950">
            <header className="flex items-center justify-between border-b border-slate-800 px-4 py-4 sm:px-6">
              <div>
                <div className="text-sm font-semibold text-slate-100">{activeRepo?.name || 'No repo selected'}</div>
                <div className="text-sm text-slate-500">Grounded codebase assistant</div>
              </div>
              <div className="flex items-center gap-3"><ThemeToggle theme={theme} onToggle={() => setTheme(theme === 'light' ? 'dark' : 'light')} /><button onClick={() => setShowUpload(true)} className="rounded-lg border border-slate-700 px-3 py-2 text-sm text-slate-300 hover:border-blue-400 hover:text-white">New Repo</button></div>
            </header>

            <div className="flex-1 overflow-y-auto px-4 py-6 sm:px-6">
              {messages.length === 0 ? (
                <div className="surface-card panel-blue flex h-full flex-col items-center justify-center rounded-2xl border border-dashed border-slate-800 bg-slate-900/40 p-8 text-center">
                  <MessageSquare className="h-10 w-10 text-slate-600" />
                  <h2 className="mt-4 text-xl font-semibold text-slate-100">Ask me anything about this repo</h2>
                  <p className="mt-2 max-w-lg text-sm text-slate-500">I can explain architecture, locate files, summarize flows, and answer code-related questions using retrieved context.</p>
                  <div className="mt-6 flex max-w-2xl flex-wrap justify-center gap-2">
                    {['Summarize this project', 'Explain the architecture', 'Show the request flow'].map((prompt) => (
                      <button key={prompt} onClick={() => setInput(prompt)} className="prompt-chip rounded-full px-4 py-2 text-sm">{prompt}</button>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="space-y-4">
                  {messages.map((message) => <MessageBubble key={message.id} message={message} />)}
                  {isTyping ? <div className="flex justify-start"><div className="rounded-2xl border border-slate-800 bg-slate-900/80 px-4 py-3 text-sm text-slate-400">Thinking…</div></div> : null}
                </div>
              )}
            </div>

            <div className="border-t border-slate-800 bg-slate-950/80 p-4 sm:p-6">
              <div className="flex items-end gap-3 rounded-2xl border border-slate-800 bg-slate-900/80 p-3">
                <textarea
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
                      e.preventDefault()
                      handleSend()
                    }
                  }}
                  placeholder="Ask about the codebase..."
                  className="min-h-[48px] flex-1 resize-none bg-transparent px-2 py-2 text-sm text-slate-200 outline-none"
                  rows={1}
                />
                <button disabled={isTyping} onClick={handleSend} className="rounded-xl bg-blue-500 p-3 text-white transition hover:bg-blue-400 disabled:cursor-not-allowed disabled:opacity-60">
                  <Send className="h-4 w-4" />
                </button>
              </div>
            </div>
          </main>
        </div>
      )}
    </div>
  )
}

export default App
