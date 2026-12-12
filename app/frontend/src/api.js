export async function askDwight(question, history, sessionId) {
  const token = document.cookie.match(/csrftoken=([^;]+)/)?.[1] ?? ''
  const response = await fetch('/api/ask', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-CSRFToken': token },
    body: JSON.stringify({ question, history, session_id: sessionId }),
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) throw new Error(data.error ?? 'Something went wrong.')
  return data
}
