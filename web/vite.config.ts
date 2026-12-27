import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  // In development the web app and the API run on two ports. In production they share one address.
  server: { proxy: { '/api': 'http://localhost:8000' } },
})
