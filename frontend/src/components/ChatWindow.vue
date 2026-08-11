<template>
  <div class="chat">
    <!-- Список чатов -->
    <aside class="sidebar">
      <header class="sidebar-header">
        <strong>Чаты</strong>
        <button class="logout" title="Выйти" @click="store.logout()">⎋</button>
      </header>

      <ul class="chat-list">
        <li
          v-for="chat in store.chats"
          :key="chat.id"
          :class="{ active: chat.id === store.activeChatId }"
          @click="store.openChat(chat.id)"
        >
          <span class="chat-name">{{ chat.name || `Чат #${chat.id}` }}</span>
          <span v-if="chat.unread" class="badge">{{ chat.unread }}</span>
        </li>
        <li v-if="!store.chats.length" class="empty-hint">
          Чатов пока нет
        </li>
      </ul>
    </aside>

    <!-- Окно чата -->
    <main class="main">
      <template v-if="store.activeChatId">
        <div class="messages" ref="messagesEl">
          <div
            v-for="msg in store.messages"
            :key="msg.id"
            :class="['message', { mine: msg.sender_id === store.userId }]"
          >
            <span v-if="msg.sender_id !== store.userId" class="sender">
              #{{ msg.sender_id }}
            </span>
            <img v-if="msg.media_url" :src="msg.media_url" class="media" />
            <span v-else class="text">{{ msg.text }}</span>
            <span class="meta">
              {{ formatTime(msg.created_at) }}
              <span
                v-if="msg.sender_id === store.userId && msg.read_by.length"
                class="tick"
                title="Прочитано"
                >✓✓</span
              >
            </span>
          </div>
        </div>

        <div v-if="store.typingUsers.length" class="typing">кто-то печатает…</div>

        <MessageInput />
      </template>

      <div v-else class="empty">Выберите чат слева</div>
    </main>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { store } from '../store'
import MessageInput from './MessageInput.vue'

const messagesEl = ref(null)

function formatTime(iso) {
  if (!iso) return ''
  return new Date(iso).toLocaleTimeString('ru-RU', {
    hour: '2-digit',
    minute: '2-digit',
  })
}

watch(
  () => store.messages.length,
  () => {
    messagesEl.value?.scrollTo({ top: messagesEl.value.scrollHeight })
  }
)
</script>

<style scoped>
.chat {
  height: 100%;
  display: flex;
}
.sidebar {
  width: 280px;
  background: #fff;
  border-right: 1px solid #e4e8ee;
  display: flex;
  flex-direction: column;
}
.sidebar-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px 16px;
  border-bottom: 1px solid #e4e8ee;
}
.logout {
  background: none;
  border: none;
  color: #8a94a6;
  font-size: 18px;
}
.chat-list {
  list-style: none;
  margin: 0;
  padding: 8px;
  overflow-y: auto;
}
.chat-list li {
  padding: 10px 12px;
  border-radius: 8px;
  cursor: pointer;
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.chat-list li:hover {
  background: #f0f2f5;
}
.chat-list li.active {
  background: #e7f0ff;
}
.badge {
  background: #1877f2;
  color: #fff;
  border-radius: 10px;
  padding: 1px 8px;
  font-size: 12px;
}
.empty-hint {
  color: #8a94a6;
  text-align: center;
  font-size: 13px;
}
.main {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: #f7f8fa;
}
.messages {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.message {
  max-width: 60%;
  background: #fff;
  border-radius: 12px;
  padding: 8px 12px;
  align-self: flex-start;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.06);
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.message.mine {
  align-self: flex-end;
  background: #dcf8c6;
}
.sender {
  font-size: 11px;
  color: #1877f2;
}
.meta {
  font-size: 11px;
  color: #8a94a6;
  align-self: flex-end;
}
.tick {
  color: #4a8df8;
}
.media {
  max-width: 240px;
  border-radius: 8px;
}
.typing {
  padding: 4px 20px;
  color: #8a94a6;
  font-size: 13px;
  font-style: italic;
}
.empty {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #8a94a6;
}
</style>
