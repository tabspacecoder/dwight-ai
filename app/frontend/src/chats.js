export const STORAGE_KEY = 'askdwight.chats'

export const newChat = () => ({ id: crypto.randomUUID(), messages: [] })
export const titleOf = (chat) => chat.messages[0]?.text ?? 'New chat'

// Saved chats come back as they were stored; anything unreadable starts a fresh chat.
export function loadChats(storage = globalThis.localStorage) {
  try {
    const saved = JSON.parse(storage.getItem(STORAGE_KEY))
    if (Array.isArray(saved) && saved.length) return saved
  } catch {
    // Storage can be blocked or corrupt; start fresh.
  }
  return [newChat()]
}

export const COLLAPSED_KEY = 'askdwight.sourcesCollapsed'

// Whether the sources panel was left collapsed. Blocked storage means expanded.
export function loadCollapsed(storage = globalThis.localStorage) {
  try {
    return storage.getItem(COLLAPSED_KEY) === '1'
  } catch {
    return false
  }
}

export function saveCollapsed(collapsed, storage = globalThis.localStorage) {
  try {
    storage.setItem(COLLAPSED_KEY, collapsed ? '1' : '0')
  } catch {
    // The panel just opens expanded next time.
  }
}

export const NOTICE_KEY = 'askdwight.noticeSeen'

// Whether the visitor has already accepted the first-visit notice. Blocked storage means show it again.
export function loadNoticeSeen(storage = globalThis.localStorage) {
  try {
    return storage.getItem(NOTICE_KEY) === '1'
  } catch {
    return false
  }
}

export function saveNoticeSeen(storage = globalThis.localStorage) {
  try {
    storage.setItem(NOTICE_KEY, '1')
  } catch {
    // The notice simply appears again next visit.
  }
}

// Remove one chat. The open chat stays open unless it is the one removed; then the first one left opens.
// Removing the last chat leaves a fresh empty one.
export function removeChat(chats, id, activeId) {
  const rest = chats.filter((c) => c.id !== id)
  const next = rest.length ? rest : [newChat()]
  return { chats: next, activeId: next.some((c) => c.id === activeId) ? activeId : next[0].id }
}
