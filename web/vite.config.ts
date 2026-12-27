import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// On a laptop the web app and the API run on two ports. In production they share one address.
const proxy = { '/api': process.env.API_URL ?? 'http://localhost:8000' }

export default defineConfig({
  plugins: [react()],
  server: { proxy },
  preview: { proxy },
})
