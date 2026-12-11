import { useEffect, useRef } from 'react'
import { NOTICE } from './constants.js'

// First-visit notice in a native modal dialog: it traps focus and closes on Escape, and
// closing it either way counts as accepted.
export default function Disclaimer({ onDone }) {
  const dialog = useRef(null)
  useEffect(() => {
    const element = dialog.current
    if (element && !element.open) {
      element.showModal()
      element.scrollTop = 0 // focus lands on the button; on a small screen start reading from the top
    }
  }, [])

  return (
    <dialog ref={dialog} className="notice panel" aria-labelledby="notice-title" onClose={onDone}>
      <h2 id="notice-title">{NOTICE.title}</h2>
      <ul>
        {NOTICE.points.map((point) => <li key={point}>{point}</li>)}
      </ul>
      <button type="button" className="notice-accept" onClick={() => dialog.current.close()}>
        {NOTICE.accept}
      </button>
    </dialog>
  )
}
