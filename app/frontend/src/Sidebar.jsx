import { useEffect, useRef } from 'react'
import Icon from './Icon.jsx'
import Mascot from './Mascot.jsx'
import StatusTicker from './StatusTicker.jsx'
import { APP_NAME, TAGLINE } from './constants.js'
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
      <div className="support" ref={slot} />
    </aside>
  )
}
