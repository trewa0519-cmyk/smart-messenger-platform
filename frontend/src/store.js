// Реактивный стор + WebSocket-клиент
import { reactive } from 'vue'
import { fetchChats, fetchMessages, markRead, notifyTyping, sendMessage } from './api'

export const store = reactive({
  token: localStorage.getItem('token') || '',
  userId: Number(localStorage.getItem('userId') || 0),
  chats: [],
  activeChatId: null,
  messages: [],
  typingUsers: [],
  error: '',

  socket: null,

  async login(accessToken, userId) {
    this.token = accessToken
    this.userId = userId
    localStorage.setItem('token', accessToken)
    localStorage.setItem('userId', String(userId))
    await this.loadChats()
    this.connectSocket()
  },

  logout() {
    this.token = ''
    this.userId = 0
    localStorage.removeItem('token')
    localStorage.removeItem('userId')
    this.socket?.close()
    this.socket = null
    this.chats = []
    this.messages = []
    this.activeChatId = null
  },

  connectSocket() {
    if (!this.token) return
    const proto = location.protocol === 'https:' ? 'wss' : 'ws'
    const socket = new WebSocket(`${proto}://${location.host}/ws/${this.userId}?token=${this.token}`)

    socket.onmessage = (event) => {
      const data = JSON.parse(event.data)

      if (data.type === 'message') {
        const msg = data.message
        if (msg.chat_id === this.activeChatId) {
          this.messages.push(msg)
        }
        this.refreshChats()
      } else if (data.type === 'typing' && data.user_id !== this.userId) {
        this.showTyping(data)
      } else if (data.type === 'read' && data.chat_id === this.activeChatId) {
        this.messages.forEach((m) => {
          if (!m.read_by.includes(data.user_id)) m.read_by.push(data.user_id)
        })
      } else if (data.type === 'error') {
        this.error = data.detail
      }
    }

    socket.onclose = () => {
      // простая авто-переподписка
      setTimeout(() => this.connectSocket(), 3000)
    }
    this.socket = socket
  },

  async loadChats() {
    this.chats = await fetchChats()
  },

  async openChat(chatId) {
    this.activeChatId = chatId
    this.messages = await fetchMessages(chatId)
    await markRead(chatId)
    this.send({ type: 'read', chat_id: chatId })
  },

  async send(text) {
    if (!text.trim()) return
    const chatId = this.activeChatId
    try {
      await sendMessage(chatId, text)
    } catch (e) {
      this.error = e.message
    }
  },

  sendTyping() {
    if (!this.activeChatId) return
    this.send({ type: 'typing', chat_id: this.activeChatId })
  },

  async refreshChats() {
    try {
      this.chats = await fetchChats()
    } catch (e) {
      this.error = e.message
    }
  },

  showTyping(data) {
    const list = [...new Set([...this.typingUsers, data.user_id])]
    this.typingUsers = list
    setTimeout(() => {
      this.typingUsers = this.typingUsers.filter((id) => id !== data.user_id)
    }, 3000)
  },
})

// WS-события через сам сокет
function patchSend() {
  const original = store.send.bind(store)
  store.send = (payload) => {
    if (typeof payload === 'string') return original(payload)
    if (store.socket?.readyState === WebSocket.OPEN) {
      store.socket.send(JSON.stringify(payload))
    }
  }
}
patchSend()
