import { defineConfig } from '@playwright/test'
import { tmpdir } from 'node:os'
import { randomUUID } from 'node:crypto'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const root = path.dirname(fileURLToPath(import.meta.url))
// Share this run's isolated backend directory with test workers that seed fixtures.
const runId = /^[0-9a-f-]{36}$/.test(process.env.E2E_RUN_ID || '') ? process.env.E2E_RUN_ID : randomUUID()
process.env.E2E_RUN_ID = runId
const dataDir = path.join(tmpdir(), `national-science-e2e-${runId}`)
process.env.E2E_DATASET_DIR = dataDir
const apiPort = Number(process.env.E2E_API_PORT || 8000)
const webPort = Number(process.env.E2E_WEB_PORT || 5173)
const apiBase = `http://127.0.0.1:${apiPort}`
const webBase = `http://127.0.0.1:${webPort}`
process.env.E2E_API_BASE = apiBase

export default defineConfig({
  testDir: './tests',
  workers: 1,
  timeout: 120_000,
  expect: { timeout: 60_000 },
  use: { baseURL: webBase, browserName: 'chromium' },
  webServer: [
    {
      command: `python -m uvicorn app.main:app --host 127.0.0.1 --port ${apiPort}`,
      cwd: path.resolve(root, '../backend'),
      url: `${apiBase}/docs`,
      reuseExistingServer: false,
      env: { DATASET_DIR: dataDir, PYTHONUTF8: '1' },
    },
    {
      command: `npm run dev -- --host 127.0.0.1 --port ${webPort} --strictPort`,
      cwd: root,
      url: webBase,
      reuseExistingServer: false,
      env: { VITE_API_URL: '/api', E2E_API_BASE: apiBase },
    },
  ],
})
