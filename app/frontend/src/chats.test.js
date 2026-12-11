import test from 'node:test'
import assert from 'node:assert/strict'
import { STORAGE_KEY, loadChats, loadCollapsed, loadNoticeSeen, removeChat, saveCollapsed, saveNoticeSeen, titleOf } from './chats.js'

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

const chat = (id, text) => ({ id, messages: text ? [{ id: `${id}-1`, text, mine: true }] : [] })

test('deleting another chat keeps the open one', () => {
  const result = removeChat([chat('a', 'one'), chat('b', 'two'), chat('c', 'three')], 'b', 'a')
  assert.deepEqual(result.chats.map((c) => c.id), ['a', 'c'])
  assert.equal(result.activeId, 'a')
})

test('deleting the open chat opens the first one left', () => {
  const result = removeChat([chat('a', 'one'), chat('b', 'two'), chat('c', 'three')], 'a', 'a')
  assert.deepEqual(result.chats.map((c) => c.id), ['b', 'c'])
  assert.equal(result.activeId, 'b')
})

test('deleting the only chat leaves one fresh empty chat, open', () => {
  const result = removeChat([chat('a', 'one')], 'a', 'a')
  assert.equal(result.chats.length, 1)
  assert.deepEqual(result.chats[0].messages, [])
  assert.equal(result.activeId, result.chats[0].id)
  assert.notEqual(result.chats[0].id, 'a')
})

test('deleting an unknown id changes nothing', () => {
  const chats = [chat('a', 'one'), chat('b', 'two')]
  const result = removeChat(chats, 'zzz', 'b')
  assert.deepEqual(result.chats, chats)
  assert.equal(result.activeId, 'b')
})
