<template>
  <div class="input-bar">
    <input
      v-model="text"
      placeholder="Сообщение…"
      @input="onInput"
      @keyup.enter="onSend"
    />
    <button :disabled="!text.trim()" @click="onSend">➤</button>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { store } from '../store'

const text = ref('')

function onInput() {
  // уведомляем собеседников о том, что мы печатаем (не чаще, чем раз в 2 сек)
  const now = Date.now()
  if (now - (lastTyping || 0) > 2000) {
    lastTyping = now
    store.sendTyping()
  }
}

let lastTyping = 0

function onSend() {
  if (!text.value.trim()) return
  store.send(text.value)
  text.value = ''
}
</script>

<style scoped>
.input-bar {
  display: flex;
  gap: 8px;
  padding: 12px 16px;
  background: #fff;
  border-top: 1px solid #e4e8ee;
}
.input-bar input {
  flex: 1;
  padding: 10px 12px;
  border: 1px solid #d8dfe6;
  border-radius: 20px;
  outline: none;
}
.input-bar input:focus {
  border-color: #1877f2;
}
.input-bar button {
  width: 42px;
  border-radius: 50%;
  border: none;
  background: #1877f2;
  color: #fff;
  font-size: 16px;
}
.input-bar button:disabled {
  opacity: 0.4;
  cursor: default;
}
</style>
