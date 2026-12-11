import { STATUS_PHRASES } from './constants.js'

// Decorative office-gag status line; the CSS cycles the phrases, 3 s each.
export default function StatusTicker({ phrases = STATUS_PHRASES }) {
  return (
    <div className="status" aria-hidden="true">
      <i />
      {phrases.map((phrase) => <span key={phrase}>{phrase}</span>)}
    </div>
  )
}
