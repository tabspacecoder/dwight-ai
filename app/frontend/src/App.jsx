import { useEffect, useReducer, useRef, useState } from 'react'
import { askDwight } from './api.js'
import { STORAGE_KEY, loadChats, loadCollapsed, loadNoticeSeen, newChat, removeChat, saveCollapsed, saveNoticeSeen, titleOf } from './chats.js'
import { APP_NAME, DISCLAIMER } from './constants.js'
import Composer from './Composer.jsx'
import Disclaimer from './Disclaimer.jsx'
import Icon from './Icon.jsx'
import Mascot from './Mascot.jsx'
import Messages from './Messages.jsx'
import { phaseReducer } from './phase.js'
import Sidebar from './Sidebar.jsx'
import Sources, { SourcesRail } from './Sources.jsx'
import Welcome, { WelcomeBrand } from './Welcome.jsx'

export default function App() {
  const [chats, setChats] = useState(loadChats)
  const [activeId, setActiveId] = useState(() => chats[0].id)
  const [pendingId, setPendingId] = useState(null)
  const [phase, dispatch] = useReducer(phaseReducer, 'idle')
  const [error, setError] = useState('')
  const [shownId, setShownId] = useState(null)
  const [collapsed, setCollapsed] = useState(loadCollapsed)
  const [noticeSeen, setNoticeSeen] = useState(loadNoticeSeen)
  const [sheetOpen, setSheetOpen] = useState(false)
  const [menuOpen, setMenuOpen] = useState(false)
  const bottom = useRef(null)

  const chat = chats.find((c) => c.id === activeId) ?? chats[0]
  const busy = pendingId !== null
  const answers = chat.messages.filter((m) => m.sources?.length)
  const current = answers.find((m) => m.id === shownId) ?? answers.at(-1)
  const model = document.getElementById('root').dataset.model

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(chats))
    } catch {
      // History is a convenience; the app works without it.
    }
  }, [chats])

  useEffect(() => {
    bottom.current?.scrollIntoView({ block: 'end' })
  }, [chat.messages.length, pendingId, activeId, error])

  // Dwight nods or shakes his head briefly, then goes back to waiting.
  useEffect(() => {
    if (phase !== 'answering' && phase !== 'notfound') return undefined
    const timer = setTimeout(() => dispatch('settle'), 1500)
    return () => clearTimeout(timer)
  }, [phase])

  const addMessage = (chatId, message) =>
    setChats((all) => all.map((c) => (c.id === chatId ? { ...c, messages: [...c.messages, message] } : c)))

  const ask = async (question) => {
    const chatId = chat.id
    setError('')
    setPendingId(chatId)
    dispatch('ask')
    addMessage(chatId, { id: crypto.randomUUID(), text: question, mine: true })
    try {
      const history = chat.messages.map((m) => ({
        role: m.mine ? 'user' : 'assistant', text: m.text, scene_ids: m.sceneIds, asked: m.asked,
      }))
      const { answer, sources, scene_ids: sceneIds } = await askDwight(question, history, chatId)
      const id = crypto.randomUUID()
      addMessage(chatId, { id, text: answer, sources, sceneIds, asked: sceneIds?.length ? question : undefined })
      setShownId(id)
      dispatch('reply')
    } catch (problem) {
      setError(problem.message)
      dispatch('fail')
    } finally {
      setPendingId(null)
    }
  }

  const open = (id) => {
    setActiveId(id)
    setError('')
    setMenuOpen(false)
    setSheetOpen(false)
  }

  const startChat = () => {
    const empty = chats.find((c) => c.messages.length === 0)
    if (empty) return open(empty.id)
    const fresh = newChat()
    setChats((all) => [fresh, ...all])
    open(fresh.id)
  }

  // Delete one chat: the open one by default (the header button), or any chat from the sidebar.
  const deleteChat = (id = chat.id) => {
    const result = removeChat(chats, id, chat.id)
    setChats(result.chats)
    if (result.activeId !== chat.id) open(result.activeId)
  }

  const collapse = (value) => {
    setCollapsed(value)
    saveCollapsed(value)
  }

  // At 1100 px and below the sources are an overlay drawer, so the chevron slides it away; wider, it folds to the rail.
  const collapseSources = () => {
    if (window.matchMedia('(max-width: 1100px)').matches) setSheetOpen(false)
    else collapse(true)
  }

  // The Sources link shows that answer's sources, opens the panel if it was collapsed, and moves focus
  // to the first card so keyboard and screen reader users land on it.
  const showSource = (message) => {
    setShownId(message)
    setSheetOpen(true)
    // The collapsed preference belongs to the desktop layout; the phone sheet has no collapsed state.
    if (window.matchMedia('(min-width: 1101px)').matches) collapse(false)
    requestAnimationFrame(() => document.getElementById('source-0')?.focus({ preventScroll: true }))
  }

  const acceptNotice = () => {
    saveNoticeSeen()
    setNoticeSeen(true)
  }

  const empty = chat.messages.length === 0

  return (
    <div className={`layout ${current ? 'has-sources' : ''} ${current && collapsed ? 'sources-collapsed' : ''}`}>
      {!noticeSeen && <Disclaimer onDone={acceptNotice} />}
      {menuOpen && <div className="dim" onClick={() => setMenuOpen(false)} />}
      <Sidebar chats={chats} activeId={chat.id} pendingId={pendingId} open={menuOpen} phase={phase} model={model}
        onOpen={open} onNew={startChat} onDelete={deleteChat} />

      <main className={empty ? 'conversation empty' : 'conversation'}>
        <header>
          <button type="button" className="icon-btn menu" aria-label="Open chats" onClick={() => setMenuOpen(true)}>
            <Icon name="menu" />
          </button>
          <div className="mobile-brand">
            <Mascot state={phase} size={36} cropped />
            <span className="app-name">{APP_NAME}</span>
          </div>
          {empty ? <WelcomeBrand /> : <h1>{titleOf(chat)}</h1>}
          {!empty && (
            <button type="button" className="icon-btn" aria-label="Delete this chat"
              onClick={() => deleteChat()} disabled={busy}>
              <Icon name="trash" />
            </button>
          )}
        </header>

        {empty ? (
          <Welcome onAsk={ask} busy={busy} />
        ) : (
          <>
            <div className="scroll">
              <div className="panel conversation-panel">
                <Messages messages={chat.messages} phase={phase} searching={pendingId === chat.id}
                  error={error} onShowSource={showSource} bottomRef={bottom} />
              </div>
            </div>
            <div className="dock">
              <Composer onAsk={ask} busy={busy} />
              <small>{DISCLAIMER}</small>
            </div>
          </>
        )}
      </main>

      {current && (
        <div className={`source-panel ${sheetOpen ? 'open' : ''} ${collapsed ? 'collapsed' : ''}`}>
          <div className="dim sheet-only" onClick={() => setSheetOpen(false)} />
          <Sources sources={current.sources} onClose={() => setSheetOpen(false)} onCollapse={collapseSources} />
          <SourcesRail onExpand={() => collapse(false)} />
        </div>
      )}
    </div>
  )
}
