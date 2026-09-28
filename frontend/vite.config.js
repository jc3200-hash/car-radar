import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    // 开发时把 /api 转发到 FastAPI，避免跨域
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
})
