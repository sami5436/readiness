import { defineConfig } from '@playwright/test'

// Runs the built app against the real API and a real database.
export default defineConfig({
  testDir: 'browser-tests',
  workers: 1, // the tests share one database
  use: { baseURL: 'http://localhost:4173', channel: 'chrome', trace: 'retain-on-failure' },
  webServer: [
    {
      command: '../.venv/bin/uvicorn readiness_api.main:app --port 8001',
      url: 'http://localhost:8001/api/fleet',
    },
    {
      command: 'API_URL=http://localhost:8001 pnpm vite preview --port 4173 --strictPort',
      url: 'http://localhost:4173',
    },
  ],
})
