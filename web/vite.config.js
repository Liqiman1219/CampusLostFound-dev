import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// 前端开发服务器：/api 代理到本地 FastAPI（127.0.0.1:5000）
// 作者：李其蔓 2024214355
export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    proxy: {
      '/api': { target: 'http://127.0.0.1:5000', changeOrigin: true }
    }
  },
  build: { outDir: 'dist', emptyOutDir: true }
})
