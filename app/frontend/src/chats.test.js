import test from 'node:test'
import assert from 'node:assert/strict'
import { STORAGE_KEY, loadChats, loadCollapsed, loadNoticeSeen, saveCollapsed, saveNoticeSeen, titleOf } from './chats.js'

const storageWith = (value) => ({ getItem: (key) => (key === STORAGE_KEY ? value : null) })

test('saved chats load as stored, including answers saved without sources', () => {
  const saved = [{ id: 'a', messages: [{ id: '1', text: 'hi', mine: true }, { id: '2', text: 'yo' }] }]
  assert.deepEqual(loadChats(storageWith(JSON.stringify(saved))), saved)
})

test('corrupt, empty or blocked storage starts one empty chat', () => {
  for (const storage of [storageWith('{nope'), storageWith('[]'), storageWith(null), undefined]) {
    const chats = loadChats(storage)
    assert.equal(chats.length, 1)
    assert.deepEqual(chats[0].messages, [])
  }
})

test('a chat is titled by its first message', () => {
  assert.equal(titleOf({ messages: [] }), 'New chat')
  assert.equal(titleOf({ messages: [{ text: 'What kind of bear is best?' }] }), 'What kind of bear is best?')
})

test('the collapsed state of the sources panel is remembered', () => {
  const store = new Map()
  const storage = { getItem: (k) => store.get(k) ?? null, setItem: (k, v) => store.set(k, v) }
  assert.equal(loadCollapsed(storage), false)
  saveCollapsed(true, storage)
  assert.equal(loadCollapsed(storage), true)
  saveCollapsed(false, storage)
  assert.equal(loadCollapsed(storage), false)
})

test('blocked storage means expanded and does not throw', () => {
  const blocked = { getItem: () => { throw new Error('blocked') }, setItem: () => { throw new Error('blocked') } }
  assert.equal(loadCollapsed(blocked), false)
  assert.doesNotThrow(() => saveCollapsed(true, blocked))
})

test('the first-visit notice is shown until it has been accepted', () => {
  const store = new Map()
  const storage = { getItem: (k) => store.get(k) ?? null, setItem: (k, v) => store.set(k, v) }
  assert.equal(loadNoticeSeen(storage), false)
  saveNoticeSeen(storage)
  assert.equal(loadNoticeSeen(storage), true)
})

test('blocked storage shows the notice again and does not throw', () => {
  const blocked = { getItem: () => { throw new Error('blocked') }, setItem: () => { throw new Error('blocked') } }
  assert.equal(loadNoticeSeen(blocked), false)
  assert.doesNotThrow(() => saveNoticeSeen(blocked))
})
