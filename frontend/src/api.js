// Запросы к gateway-api (/auth/*, /api/*)

const BASE = import.meta.env.VITE_API_URL || '/api'

async function request(path, options = {}) {
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) }
  const token = localStorage.getItem('token')
  if (token) headers.Authorization = `Bearer ${token}`

  const response = await fetch(path, { ...options, headers })
  const data = await response.json().catch(() => ({}))

  if (!response.ok) {
    throw new Error(data.detail || `Ошибка ${response.status}`)
  }
  return data
}

// ---------- Auth ----------

export async function sendCode(phone) {
  return request('/auth/send-code', {
    method: 'POST',
    body: JSON.stringify({ phone }),
  })
}

export async function verifyCode(phone, code) {
  return request('/auth/verify-code', {
    method: 'POST',
    body: JSON.stringify({ phone, code }),
  })
}

// ---------- Chats ----------

export async function fetchChats() {
  return request(`${BASE}/chats`)
}

export async function fetchMessages(chatId, beforeId) {
  const query = beforeId ? `?before_id=${beforeId}` : ''
  return request(`${BASE}/chats/${chatId}/messages${query}`)
}

export async function sendMessage(chatId, text) {
  return request(`${BASE}/chats/${chatId}/messages`, {
    method: 'POST',
    body: JSON.stringify({ text }),
  })
}

export async function markRead(chatId) {
  return request(`${BASE}/chats/${chatId}/read`, { method: 'POST' })
}

export async function notifyTyping(chatId) {
  return request(`${BASE}/chats/${chatId}/typing`, { method: 'POST' })
}

export async function createChat(name, memberIds) {
  return request(`${BASE}/chats`, {
    method: 'POST',
    body: JSON.stringify({ name, member_ids: memberIds }),
  })
}
