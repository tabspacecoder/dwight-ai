export const csrfToken = () => document.cookie.match(/csrftoken=([^;]+)/)?.[1] ?? ''

export async function askDwight(question, history, sessionId) {
  const response = await fetch('/api/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken() },
    body: JSON.stringify({ question, history, session_id: sessionId }),
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(data.error ?? 'Something went wrong.')
  return data
}
