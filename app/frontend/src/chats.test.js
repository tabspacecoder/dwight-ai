import test from 'node:test'
import assert from 'node:assert/strict'
import { STORAGE_KEY, loadChats, titleOf } from './chats.js'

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
