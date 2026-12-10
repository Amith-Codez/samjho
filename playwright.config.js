import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: 'tests/e2e',
  timeout: 60000,
  expect: { timeout: 15000 },
  use: { baseURL: 'http://127.0.0.1:8777' },
  webServer: {
    command: '.venv/bin/uvicorn app.main:app --port 8777',
    url: 'http://127.0.0.1:8777/api/health',
    reuseExistingServer: false,
    env: { GEMINI_API_KEY: '', GROQ_API_KEY: '' },
  },
});
