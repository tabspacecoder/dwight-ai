import { useState } from 'react'
import Bubble from './Bubble.jsx'
import Composer from './Composer.jsx'
import DeskDecor from './DeskDecor.jsx'
import Mascot from './Mascot.jsx'
import { APP_NAME, DISCLAIMER, SUGGESTIONS, TAGLINE, pokeLine } from './constants.js'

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
          <Bubble key={pokes} role="bot" className="say" aria-live="polite"
            style={{ animationName: pokes % 2 ? 'bpop2' : 'bpop' }}>
            {pokeLine(pokes)}
          </Bubble>
          <button type="button" className="poke" aria-label="Poke Dwight" onClick={() => setPokes((n) => n + 1)} />
          <div className="swivel" style={spin}>
            <Mascot size={150} label="Mascot: a beet in a mustard shirt, arms crossed" />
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
