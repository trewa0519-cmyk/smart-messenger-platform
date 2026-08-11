import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// В dev режиме Vite проксирует /auth, /api и /ws на бэкенд.
// Адреса можно переопределить переменными окружения:
//   GATEWAY_HOST (по умолчанию localhost) и WS_TARGET (по умолчанию ws://localhost:8002).
const gatewayHost = process.env.GATEWAY_HOST || 'localhost'
const wsTarget = process.env.WS_TARGET || 'ws://localhost:8002'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    host: true,
    proxy: {
      '/auth': `http://${gatewayHost}:8000`,
      '/api': `http://${gatewayHost}:8000`,
      '/ws': { target: wsTarget, ws: true },
    },
  },
})
