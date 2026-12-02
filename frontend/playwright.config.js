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

export default defineConfig({
  testDir: './tests',
  workers: 1,
  timeout: 120_000,
  expect: { timeout: 60_000 },
  use: { baseURL: 'http://127.0.0.1:5173', browserName: 'chromium' },
  webServer: [
    {
      command: 'python -m uvicorn app.main:app --host 127.0.0.1 --port 8000',
      cwd: path.resolve(root, '../backend'),
      url: 'http://127.0.0.1:8000/docs',
      reuseExistingServer: false,
      env: { DATASET_DIR: dataDir, PYTHONUTF8: '1' },
    },
    {
      command: 'npm run dev -- --host 127.0.0.1 --port 5173 --strictPort',
      cwd: root,
      url: 'http://127.0.0.1:5173',
      reuseExistingServer: false,
    },
  ],
})
