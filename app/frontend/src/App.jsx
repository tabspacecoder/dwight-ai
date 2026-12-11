import { useEffect, useRef, useState } from 'react'
import Dwight from './Dwight.jsx'

const STORAGE_KEY = 'askdwight.chats'
const SUGGESTIONS = [
  'What kind of bear is best?',
  'What does one Schrute Buck get you?',
  'Where do you keep your Dundies?',
  'Have you shunned Andy Bernard?',
]
const DISCLAIMER = 'Answers come from a fine-tuned model and can be wrong. Check the sources.'

const newChat = () => ({ id: crypto.randomUUID(), messages: [] })
const titleOf = (chat) => chat.messages[0]?.text ?? 'New chat'

function loadChats() {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY))
    if (Array.isArray(saved) && saved.length) return saved
  } catch {
    // Storage can be blocked or corrupt; start fresh.
  }
  return [newChat()]
}

async function askDwight(question, history) {
  const token = document.cookie.match(/csrftoken=([^;]+)/)?.[1] ?? ''
  const response = await fetch('/api/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': token },
    body: JSON.stringify({ question, history }),
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(data.error ?? 'Something went wrong.')
  return data
}

const ICONS = {
  plus: 'M12 5v14M5 12h14',
  send: 'M12 19V5M5 12l7-7 7 7',
  trash: 'M4 7h16M10 11v6M14 11v6M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12M9 7V4h6v3',
  menu: 'M4 7h16M4 12h16M4 17h16',
  close: 'M6 6l12 12M18 6L6 18',
}

function Icon({ name }) {
  return (
    <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor"
      strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={ICONS[name]} />
    </svg>
  )
}

// Decorative index cards drifting behind the welcome screen.
const CARDS = [
  { style: { left: '2%', top: '22%', '--tilt': '-6deg' }, mark: 2 },
  { style: { left: '3%', top: '58%', '--tilt': '5deg', animationDelay: '-2.5s' }, mark: -1 },
  { style: { right: '2%', top: '28%', '--tilt': '7deg', animationDelay: '-4s' }, mark: 1 },
  { style: { right: '3%', top: '62%', '--tilt': '-4deg', animationDelay: '-1s' }, mark: -1 },
]

function Cards() {
  return CARDS.map((card, index) => (
    <div key={index} className="card" aria-hidden="true" style={card.style}>
      <span className="eyebrow">TRANSCRIPT</span>
      {['100%', '80%', '60%'].map((width, line) => (
        <i key={width} className={line === card.mark ? 'marked' : ''} style={{ width }} />
      ))}
    </div>
  ))
}

function Composer({ onAsk, busy }) {
  const [text, setText] = useState('')
  const submit = (event) => {
    event.preventDefault()
    const question = text.trim()
    if (!question || busy) return
    onAsk(question)
    setText('')
  }
  return (
    <form className="composer" onSubmit={submit}>
      <textarea rows="1" value={text} maxLength={300} aria-label="Ask a question"
        placeholder="Ask about the office" autoFocus
        onChange={(event) => setText(event.target.value)}
        onKeyDown={(event) => {
          if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) submit(event)
        }} />
      <button type="submit" className="send" aria-label="Send question" disabled={busy || !text.trim()}>
        <Icon name="send" />
      </button>
    </form>
  )
}

function Sources({ sources, selected, onClose }) {
  useEffect(() => {
    document.getElementById(`source-${selected}`)?.scrollIntoView({ block: 'nearest' })
  }, [selected, sources])

  return (
    <section className="sources" aria-label="Sources for this answer">
      <header>
        <h2>Sources for this answer</h2>
        <button type="button" className="icon sheet-only" aria-label="Close sources" onClick={onClose}>
          <Icon name="close" />
        </button>
      </header>
      {sources.map((source, index) => (
        <article key={index} id={`source-${index}`} className={index === selected ? 'selected' : ''}>
          <div className="card-top">
            <span className="eyebrow">SEASON {source.season} · EPISODE {source.episode}</span>
            <span className="number">{index + 1}</span>
          </div>
          <h3>{source.title}</h3>
          <div className="lines">
            {source.text.trim().split('\n').map((line, i) => {
              const [speaker, ...rest] = line.split(': ')
              return (
                <p key={i}>
                  {rest.length ? <><b>{speaker}</b><br />{rest.join(': ')}</> : line}
                </p>
              )
            })}
          </div>
        </article>
      ))}
    </section>
  )
}

export default function App() {
  const [chats, setChats] = useState(loadChats)
  const [activeId, setActiveId] = useState(() => chats[0].id)
  const [pendingId, setPendingId] = useState(null)
  const [error, setError] = useState('')
  const [shown, setShown] = useState({ message: null, source: 0 })
  const [sheetOpen, setSheetOpen] = useState(false)
  const [menuOpen, setMenuOpen] = useState(false)
  const bottom = useRef(null)

  const chat = chats.find((c) => c.id === activeId) ?? chats[0]
  const busy = pendingId !== null
  const answers = chat.messages.filter((m) => m.sources?.length)
  const current = answers.find((m) => m.id === shown.message) ?? answers.at(-1)

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(chats))
    } catch {
      // History is a convenience; the app works without it.
    }
  }, [chats])

  useEffect(() => {
    bottom.current?.scrollIntoView({ block: 'end' })
  }, [chat.messages.length, pendingId, activeId])

  const addMessage = (chatId, message) =>
    setChats((all) => all.map((c) => (c.id === chatId ? { ...c, messages: [...c.messages, message] } : c)))

  const ask = async (question) => {
    const chatId = chat.id
    setError('')
    setPendingId(chatId)
    addMessage(chatId, { id: crypto.randomUUID(), text: question, mine: true })
    try {
      const history = chat.messages.map((m) => ({
        role: m.mine ? 'user' : 'assistant', text: m.text, scene_ids: m.sceneIds, asked: m.asked,
      }))
      const { answer, sources, scene_ids: sceneIds } = await askDwight(question, history)
      const id = crypto.randomUUID()
      addMessage(chatId, { id, text: answer, sources, sceneIds, asked: sceneIds?.length ? question : undefined })
      setShown({ message: id, source: 0 })
    } catch (problem) {
      setError(problem.message)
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

  const deleteChat = () => {
    const rest = chats.filter((c) => c.id !== chat.id)
    const next = rest.length ? rest : [newChat()]
    setChats(next)
    open(next[0].id)
  }

  const showSource = (message, source) => {
    setShown({ message, source })
    setSheetOpen(true)
  }

  const empty = chat.messages.length === 0

  return (
    <div className={`layout ${current ? 'has-sources' : ''}`}>
      {menuOpen && <div className="dim" onClick={() => setMenuOpen(false)} />}
      <aside className={`sidebar ${menuOpen ? 'open' : ''}`}>
        <div className="brand">
          <Dwight size={46} cropped />
          <div>
            <strong>AskDwight</strong>
            <span>Office transcripts</span>
          </div>
        </div>
        <button type="button" className="new-chat" onClick={startChat}>
          <Icon name="plus" /> New chat
        </button>
        <nav aria-label="Recent chats">
          <span className="eyebrow">RECENT</span>
          {chats.filter((c) => c.messages.length).map((c) => (
            <button type="button" key={c.id} onClick={() => open(c.id)}
              aria-current={c.id === chat.id ? 'page' : undefined}>
              {titleOf(c)}
            </button>
          ))}
        </nav>
        <div className="model">
          <span className="eyebrow">MODEL</span>
          <span>{document.getElementById('root').dataset.model}, LoRA fine-tune</span>
        </div>
      </aside>

      <main className={empty ? 'conversation empty' : 'conversation'}>
        <header>
          <button type="button" className="icon menu" aria-label="Open chats" onClick={() => setMenuOpen(true)}>
            <Icon name="menu" />
          </button>
          <h1>{empty ? 'AskDwight' : titleOf(chat)}</h1>
          {!empty && (
            <button type="button" className="icon" aria-label="Delete this chat"
              onClick={deleteChat} disabled={busy}>
              <Icon name="trash" />
            </button>
          )}
        </header>

        {empty ? (
          <>
          <Cards />
          <div className="welcome">
            <div className="mascot">
              <span className="hello">Ask away.</span>
              <Dwight size={190} cropped mood="greeting" label="Dwight mascot" />
            </div>
            <h2>Ask anything about the office.</h2>
            <p>A fine-tuned model reads scenes from the transcripts first, and factual answers show the scenes they came from. Anything else is just a chat.</p>
            <Composer onAsk={ask} busy={busy} />
            <div className="suggestions">
              {SUGGESTIONS.map((s) => (
                <button type="button" key={s} onClick={() => ask(s)} disabled={busy}>{s}</button>
              ))}
            </div>
            <small>{DISCLAIMER}</small>
          </div>
          </>
        ) : (
          <>
            <div className="scroll">
              <div className="messages" aria-live="polite">
                {chat.messages.map((message) =>
                  message.mine ? (
                    <div key={message.id} className="mine msg">{message.text}</div>
                  ) : (
                    <div key={message.id} className="reply msg">
                      <Dwight size={40} cropped />
                      <div>
                        <span className="eyebrow">ASKDWIGHT</span>
                        <p>{message.text}</p>
                        {message.sources.length > 0 && <div className="chips">
                          {message.sources.map((source, index) => (
                            <button type="button" key={index} onClick={() => showSource(message.id, index)}
                              aria-label={`Source ${index + 1}: ${source.title}`}>
                              <b>{index + 1}</b> {source.title}
                            </button>
                          ))}
                        </div>}
                      </div>
                    </div>
                  ),
                )}
                {pendingId === chat.id && (
                  <div className="thinking msg" role="status">
                    <Dwight size={40} cropped mood="thinking" />
                    <div>
                      <span>Searching the transcripts</span>
                      <span className="dots" aria-hidden="true"><i /><i /><i /></span>
                    </div>
                  </div>
                )}
                {error && <p className="error" role="alert">{error}</p>}
                <div ref={bottom} />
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
        <div className={`source-panel ${sheetOpen ? 'open' : ''}`}>
          <div className="dim sheet-only" onClick={() => setSheetOpen(false)} />
          <Sources sources={current.sources} selected={current.id === shown.message ? shown.source : 0}
            onClose={() => setSheetOpen(false)} />
        </div>
      )}
    </div>
  )
}
