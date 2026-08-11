<template>
  <div class="auth">
    <div class="card">
      <h1>💬 Smart Messenger</h1>

      <p v-if="store.error" class="error">{{ store.error }}</p>

      <!-- Шаг 1: номер телефона -->
      <template v-if="!codeSent">
        <input
          v-model="phone"
          placeholder="+7 999 123-45-67"
          @keyup.enter="onSend"
        />
        <button :disabled="busy || !phone" @click="onSend">
          {{ busy ? 'Отправляем…' : 'Получить код' }}
        </button>
        <p class="hint">
          В mock-режиме код появится в логах auth-service
        </p>
      </template>

      <!-- Шаг 2: код из SMS -->
      <template v-else>
        <input
          v-model="code"
          placeholder="6-значный код"
          maxlength="6"
          @keyup.enter="onVerify"
        />
        <button :disabled="busy || code.length !== 6" @click="onVerify">
          {{ busy ? 'Проверяем…' : 'Войти' }}
        </button>
        <button class="link" :disabled="busy" @click="codeSent = false">
          ← Другой номер
        </button>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { sendCode, verifyCode } from '../api'
import { store } from '../store'

const phone = ref('')
const code = ref('')
const codeSent = ref(false)
const busy = ref(false)

function parseJwt(token) {
  const payload = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')
  return JSON.parse(decodeURIComponent(escape(atob(payload))))
}

async function onSend() {
  busy.value = true
  try {
    await sendCode(phone.value)
    codeSent.value = true
    store.error = ''
  } catch (e) {
    store.error = e.message
  } finally {
    busy.value = false
  }
}

async function onVerify() {
  busy.value = true
  try {
    const data = await verifyCode(phone.value, code.value)
    const payload = parseJwt(data.access_token)
    await store.login(data.access_token, Number(payload.sub))
  } catch (e) {
    store.error = e.message
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
.auth {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
}
.card {
  background: #fff;
  border-radius: 12px;
  padding: 32px;
  width: 340px;
  box-shadow: 0 4px 24px rgba(0, 0, 0, 0.08);
  display: flex;
  flex-direction: column;
  gap: 12px;
}
h1 {
  margin: 0 0 8px;
  font-size: 20px;
  text-align: center;
}
input {
  padding: 10px 12px;
  border: 1px solid #d8dfe6;
  border-radius: 8px;
  outline: none;
}
input:focus {
  border-color: #1877f2;
}
button {
  padding: 10px 12px;
  border: none;
  border-radius: 8px;
  background: #1877f2;
  color: #fff;
  font-weight: 600;
}
button:disabled {
  opacity: 0.5;
  cursor: default;
}
button.link {
  background: none;
  color: #1877f2;
  padding: 4px;
}
.error {
  color: #d93025;
  margin: 0;
  font-size: 14px;
}
.hint {
  color: #8a94a6;
  font-size: 12px;
  margin: 0;
  text-align: center;
}
</style>
