import { useState } from 'react'
import Icon from './Icon.jsx'

export default function Composer({ onAsk, busy, large = false }) {
  const [text, setText] = useState('')
  const submit = (event) => {
    event.preventDefault()
    const question = text.trim()
    if (!question || busy) return
    onAsk(question)
    setText('')
  }
  return (
    <form className={`composer ${large ? 'large' : ''}`} onSubmit={submit}>
      <label htmlFor="ask" className="sr-only">Ask a question</label>
      <textarea id="ask" rows="1" value={text} maxLength={300}
        placeholder="Ask about the office" autoFocus
        onChange={(event) => setText(event.target.value)}
        onKeyDown={(event) => {
          if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) submit(event)
        }} />
      <button type="submit" className="send" aria-label="Send question" disabled={busy || !text.trim()}>
        <Icon name="send" size={large ? 22 : 20} />
      </button>
    </form>
  )
}
