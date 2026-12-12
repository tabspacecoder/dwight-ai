import test from 'node:test'
import assert from 'node:assert/strict'
import { trackVisit, visibleClock } from './analytics.js'

const fakeTime = () => {
  let t = 0
  return { now: () => t, pass: (ms) => { t += ms } }
}

test('the clock only counts while the page is on screen', () => {
  const time = fakeTime()
  const clock = visibleClock(time.now)
  clock.show()
  time.pass(10000)
  clock.hide()
  time.pass(60000)
  clock.show()
  time.pass(5000)
  assert.equal(clock.seconds(), 15)
})

test('a long gap, such as a sleeping laptop, counts as 30 seconds at most', () => {
  const time = fakeTime()
  const clock = visibleClock(time.now)
  clock.show()
  time.pass(3600000)
  assert.equal(clock.seconds(), 30)
})

function fakePage({ search = '', referrer = '' } = {}) {
  const time = fakeTime()
  const listeners = {}
  const sent = []
  let beat
  const doc = { referrer, visibilityState: 'visible', addEventListener: (name, fn) => { listeners[name] = fn } }
  const win = {
    location: { search },
    performance: { now: time.now },
    addEventListener: (name, fn) => { listeners[name] = fn },
    setInterval: (fn) => { beat = fn },
  }
  trackVisit({ doc, win, send: (body) => sent.push(body) })
  return { time, listeners, sent, doc, beat: () => beat() }
}

test('the first report names the source and keeps only the referring host', () => {
  const { sent } = fakePage({ search: '?utm_source=resume', referrer: 'https://www.linkedin.com/in/someone?x=1' })
  assert.equal(sent.length, 1)
  assert.match(sent[0].id, /^[0-9a-f]{32}$/)
  assert.deepEqual({ ...sent[0], id: '' }, { id: '', seconds: 0, referrer: 'www.linkedin.com', utm: 'resume' })
})

test('it reports on each beat and when the page is hidden, and stays quiet while hidden', () => {
  const page = fakePage()
  page.time.pass(15000)
  page.beat()
  page.time.pass(5000)
  page.doc.visibilityState = 'hidden'
  page.listeners.visibilitychange()
  page.time.pass(15000)
  page.beat()
  assert.deepEqual(page.sent.map((body) => body.seconds), [0, 15, 20])
  assert.equal(new Set(page.sent.map((body) => body.id)).size, 1)
})
