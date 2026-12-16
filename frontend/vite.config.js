import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  server: {
    // In development, send /api requests to the FastAPI server.
    // In production FastAPI serves this app itself, so no proxy is needed.
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
})
