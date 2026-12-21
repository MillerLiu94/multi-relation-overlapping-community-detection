import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: process.env.E2E_API_BASE ? { proxy: { '/api': process.env.E2E_API_BASE } } : undefined,
})
