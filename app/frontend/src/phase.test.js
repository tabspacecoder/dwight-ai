import test from 'node:test'
import assert from 'node:assert/strict'
import { phaseReducer } from './phase.js'

const PHASES = ['idle', 'searching', 'answering', 'notfound']

test('ask always starts searching', () => {
  for (const phase of PHASES) assert.equal(phaseReducer(phase, 'ask'), 'searching')
})

test('a reply answers only while searching', () => {
  assert.equal(phaseReducer('searching', 'reply'), 'answering')
  assert.equal(phaseReducer('idle', 'reply'), 'idle')
})

test('a failure shakes only while searching', () => {
  assert.equal(phaseReducer('searching', 'fail'), 'notfound')
  assert.equal(phaseReducer('idle', 'fail'), 'idle')
})

test('settle returns answering and notfound to idle, and leaves searching alone', () => {
  assert.equal(phaseReducer('answering', 'settle'), 'idle')
  assert.equal(phaseReducer('notfound', 'settle'), 'idle')
  assert.equal(phaseReducer('searching', 'settle'), 'searching')
})
