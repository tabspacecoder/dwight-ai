import { useEffect, useRef } from 'react'
import Icon from './Icon.jsx'
import Mascot from './Mascot.jsx'
import StatusTicker from './StatusTicker.jsx'
import { ABOUT_URL, APP_NAME, GITHUB_URL, TAGLINE } from './constants.js'
import { titleOf } from './chats.js'

export default function Sidebar({ chats, activeId, pendingId, open, phase, model, onOpen, onNew, onDelete }) {
  const slot = useRef(null)

  // The Buy Me a Coffee button is drawn by a third-party script in home.html; show it here.
  useEffect(() => {
    const button = document.getElementById('bmc-source')
    if (!button || !slot.current) return undefined
    slot.current.appendChild(button)
    button.hidden = false
    return () => {
      button.hidden = true
      document.body.appendChild(button)
    }
  }, [])

  return (
    <aside className={`sidebar ${open ? 'open' : ''}`}>
      <div className="brand">
        <Mascot state={phase} size={46} cropped />
        <div>
          <strong>{APP_NAME}</strong>
          <span>{TAGLINE}</span>
        </div>
      </div>
      <button type="button" className="new-chat" onClick={onNew}>
        <Icon name="plus" size={18} /> New chat
      </button>
      <nav aria-label="Recent chats">
        <span className="eyebrow">RECENT</span>
        {chats.filter((c) => c.messages.length).map((c) => (
          <div key={c.id} className={`chat-row ${c.id === activeId ? 'active' : ''}`}>
            <button type="button" className="chat-open" onClick={() => onOpen(c.id)}
              aria-current={c.id === activeId ? 'page' : undefined}>
              {titleOf(c)}
            </button>
            <button type="button" className="chat-delete" aria-label={`Delete chat: ${titleOf(c)}`}
              disabled={c.id === pendingId} onClick={() => onDelete(c.id)}>
              <Icon name="trash" size={16} />
            </button>
          </div>
        ))}
      </nav>
      <div className="model">
        <span className="eyebrow">MODEL</span>
        <span>{model}, LoRA fine-tune</span>
        <StatusTicker />
      </div>
      <div className="footer-links">
        <div className="support" ref={slot} />
        <div className="ext-links">
          <a className="ext-link github" href={GITHUB_URL} target="_blank" rel="noopener noreferrer"
            aria-label="GitHub repository (opens in a new tab)">
            <svg viewBox="0 0 24 24" width="22" height="22" fill="currentColor" aria-hidden="true">
              <path d="M12 .5C5.65.5.5 5.65.5 12c0 5.08 3.29 9.39 7.86 10.91.58.1.79-.25.79-.56v-2c-3.2.7-3.88-1.36-3.88-1.36-.52-1.33-1.28-1.68-1.28-1.68-1.05-.72.08-.7.08-.7 1.16.08 1.77 1.19 1.77 1.19 1.03 1.77 2.7 1.26 3.36.96.1-.75.4-1.26.73-1.55-2.55-.29-5.24-1.28-5.24-5.68 0-1.25.45-2.28 1.18-3.08-.12-.29-.51-1.46.11-3.04 0 0 .96-.31 3.15 1.18a10.9 10.9 0 0 1 5.74 0c2.19-1.49 3.15-1.18 3.15-1.18.62 1.58.23 2.75.11 3.04.74.8 1.18 1.83 1.18 3.08 0 4.41-2.69 5.38-5.25 5.67.41.36.78 1.06.78 2.14v3.17c0 .31.21.67.8.56A11.5 11.5 0 0 0 23.5 12C23.5 5.65 18.35.5 12 .5z" />
            </svg>
          </a>
          <a className="ext-link about" href={ABOUT_URL} target="_blank" rel="noopener noreferrer">
            About me
            <span className="sr-only"> (opens in a new tab)</span>
          </a>
        </div>
      </div>
    </aside>
  )
}
