import Icon from './Icon.jsx'
import Mascot from './Mascot.jsx'
import StatusTicker from './StatusTicker.jsx'
import { APP_NAME, TAGLINE } from './constants.js'
import { titleOf } from './chats.js'

export default function Sidebar({ chats, activeId, open, phase, model, onOpen, onNew }) {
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
          <button type="button" key={c.id} onClick={() => onOpen(c.id)}
            aria-current={c.id === activeId ? 'page' : undefined}>
            {titleOf(c)}
          </button>
        ))}
      </nav>
      <div className="model">
        <span className="eyebrow">MODEL</span>
        <span>{model}, LoRA fine-tune</span>
        <StatusTicker />
      </div>
    </aside>
  )
}
