import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// В dev режиме Vite проксирует /auth, /api и /ws на gateway-api
export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    host: true,
    proxy: {
      '/auth': 'http://gateway-api:8000',
      '/api': 'http://gateway-api:8000',
      '/ws': { target: 'ws://gateway-api:8000', ws: true },
    },
  },
})
