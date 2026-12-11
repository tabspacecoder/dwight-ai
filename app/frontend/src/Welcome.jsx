import { useState } from 'react'
import Composer from './Composer.jsx'
import DeskDecor from './DeskDecor.jsx'
import Mascot from './Mascot.jsx'
import { APP_NAME, DISCLAIMER, SUGGESTIONS, TAGLINE, pokeLine } from './constants.js'

function Chair() {
  return (
    <svg className="chair" viewBox="0 0 120 56" width="150" height="70" aria-hidden="true">
      <ellipse cx="60" cy="52" rx="42" ry="4" fill="#1c2330" opacity=".12" />
      <g stroke="#3a4756" strokeLinecap="round" fill="none">
        <path d="M60 18V38" strokeWidth="5" />
        <path d="M60 38L30 48M60 38L90 48M60 38V49" strokeWidth="4" />
      </g>
      <circle cx="30" cy="49" r="3.5" fill="#1c2330" />
      <circle cx="90" cy="49" r="3.5" fill="#1c2330" />
      <circle cx="60" cy="50" r="3.5" fill="#1c2330" />
      <ellipse cx="60" cy="12" rx="44" ry="10" fill="#3a4756" />
    </svg>
  )
}

export default function Welcome({ onAsk, busy }) {
  const [pokes, setPokes] = useState(0)
  const spin = pokes
    ? { animation: `swivel 9s ease-in-out infinite, ${pokes % 2 ? 'spinA' : 'spinB'} .9s ease-in-out` }
    : undefined
  return (
    <>
      <DeskDecor />
      <div className="welcome">
        <div className="hero roll">
          <span key={pokes} className="say" aria-live="polite"
            style={{ animationName: pokes % 2 ? 'pop2' : 'pop' }}>{pokeLine(pokes)}</span>
          <button type="button" className="poke" aria-label="Poke Dwight" onClick={() => setPokes((n) => n + 1)} />
          <div className="swivel" style={spin}>
            <Mascot size={190} mood="greeting" label="Dwight, sitting on a swivel chair" />
            <Chair />
          </div>
        </div>
        <h2>Ask anything about the office.</h2>
        <p>A fine-tuned model reads scenes from the transcripts first, and factual answers show the scenes they came from. Anything else is just a chat.</p>
        <Composer onAsk={onAsk} busy={busy} large />
        <div className="suggestions">
          {SUGGESTIONS.map((s) => (
            <button type="button" key={s} onClick={() => onAsk(s)} disabled={busy}>{s}</button>
          ))}
        </div>
        <small>{DISCLAIMER}</small>
      </div>
    </>
  )
}

export const WelcomeBrand = () => (
  <div className="welcome-brand">
    <span className="app-name">{APP_NAME}</span>
    <span>{TAGLINE}</span>
  </div>
)
