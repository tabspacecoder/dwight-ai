import test from 'node:test'
import assert from 'node:assert/strict'
import { POKE_LINES, STATUS_PHRASES, pokeLine } from './constants.js'

test('pokeLine starts with the greeting and cycles', () => {
  assert.equal(pokeLine(0), 'Ask away.')
  assert.equal(pokeLine(POKE_LINES.length), 'Ask away.')
  assert.equal(pokeLine(POKE_LINES.length + 1), POKE_LINES[1])
})

test('status ticker has four phrases', () => {
  assert.equal(STATUS_PHRASES.length, 4)
})
