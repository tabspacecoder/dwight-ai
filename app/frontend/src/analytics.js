// Visitor counting. No cookie and nothing saved in the browser: the id lives only as long as the page.
import { csrfToken } from './api.js'

const BEAT = 15000
const MAX_GAP = 30000

// Time on screen. A gap longer than MAX_GAP (a sleeping laptop) is not all counted.
export function visibleClock(now) {
  let total = 0
  let last = null
  const tick = () => {
    if (last === null) return
    const time = now()
    total += Math.min(time - last, MAX_GAP)
    last = time
  }
  return {
    show() { last ??= now() },
    hide() { tick(); last = null },
    seconds() { tick(); return Math.round(total / 1000) },
  }
}

// Only the site's name leaves the browser, never the rest of the referring address.
const hostOf = (url) => {
  try {
    return new URL(url).hostname
  } catch {
    return ''
  }
}

const post = (body) => fetch('/api/visit', {
  method: 'POST',
  keepalive: true,
  headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken() },
  body: JSON.stringify(body),
}).catch(() => {})

export function trackVisit({ doc = document, win = window, send = post } = {}) {
  const id = Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) => b.toString(16).padStart(2, '0')).join('')
  const referrer = hostOf(doc.referrer)
  const utm = new URLSearchParams(win.location.search).get('utm_source') ?? ''
  const clock = visibleClock(() => win.performance.now())
  const visible = () => doc.visibilityState === 'visible'
  const report = () => send({ id, seconds: clock.seconds(), referrer, utm })

  if (visible()) clock.show()
  report()
  doc.addEventListener('visibilitychange', () => {
    if (visible()) return clock.show()
    clock.hide()
    report()
  })
  win.addEventListener('pagehide', report)
  win.setInterval(() => { if (visible()) report() }, BEAT)
}
