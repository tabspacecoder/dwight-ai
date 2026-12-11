import Bubble from './Bubble.jsx'
import Mascot from './Mascot.jsx'

function Cabinet() {
  return (
    <svg viewBox="0 0 44 40" width="44" height="40" fill="none" stroke="#1c2330" strokeWidth="2"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" style={{ overflow: 'visible' }}>
      <rect x="18" y="4" width="24" height="34" rx="2" />
      <path d="M18 15H42M18 26H42" />
      <g className="cab-drawer"><path d="M26 9.5H34M26 20.5H34M26 31.5H34" /></g>
      <rect className="cab-card" x="2" y="6" width="12" height="8" rx="1.5" fill="#f2c66d" stroke="#1c2330" />
    </svg>
  )
}

export default function Messages({ messages, phase, searching, error, onShowSource, bottomRef }) {
  const last = messages.findLast((m) => !m.mine)
  const lastReply = last?.id
  return (
    <div className="messages">
      {/* One long-lived live region: a bubble that mounts with its text already inside is often not announced. */}
      <div className="sr-only" role="status" aria-live="polite">{phase === 'answering' ? last?.text : ''}</div>
      {messages.map((message) =>
        message.mine ? (
          <Bubble key={message.id} role="me" className="mine">{message.text}</Bubble>
        ) : (
          <div key={message.id} className="reply msg">
            <div className="avatar-slot">
              <Mascot size={44} cropped state={message.id === lastReply && phase === 'answering' ? 'answering' : 'idle'} />
            </div>
            <Bubble role="bot" aria-busy={searching}>
              <span className="eyebrow">ASKDWIGHT</span>
              <p>{message.text}</p>
              {message.sources?.length > 0 && (
                <div className="chips">
                  {message.sources.map((source, index) => (
                    <button type="button" key={index} onClick={() => onShowSource(message.id, index)}
                      aria-label={`Source ${index + 1}: ${source.title}`}>
                      <b>{index + 1}</b> {source.title}
                    </button>
                  ))}
                </div>
              )}
            </Bubble>
          </div>
        ),
      )}
      {searching && (
        <div className="reply think-row msg" role="status">
          <Mascot size={44} cropped state="searching" />
          <Bubble role="think">
            <span className="sfx">HMMM...</span>
            <span className="think-text">Searching the transcripts</span>
            <span className="think-art">
              <span className="dots" aria-hidden="true"><i /><i /><i /></span>
              <Cabinet />
            </span>
          </Bubble>
        </div>
      )}
      {error && (
        <div className="reply error-row msg">
          <Mascot size={44} cropped state={phase === 'notfound' ? 'notfound' : 'idle'} />
          <Bubble role="bot" className="bub-error">
            <p role="alert">{error}</p>
          </Bubble>
        </div>
      )}
      <div ref={bottomRef} />
    </div>
  )
}
