<template>
  <div class="app">
    <AuthScreen v-if="!store.token" />
    <ChatWindow v-else />
  </div>
</template>

<script setup>
import { store } from './store'
import AuthScreen from './components/AuthScreen.vue'
import ChatWindow from './components/ChatWindow.vue'
</script>
