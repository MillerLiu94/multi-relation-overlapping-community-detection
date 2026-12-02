import { defineConfig } from '@playwright/test'
import { tmpdir } from 'node:os'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
const root = path.dirname(fileURLToPath(import.meta.url))
export default defineConfig({
  testDir: './timeout-tests', workers: 1, timeout: 120_000,
  expect: { timeout: 30_000 },
  use: { baseURL: 'http://127.0.0.1:15177', browserName: 'chromium', launchOptions: { args: ['--disable-web-security'] } },
  webServer: [
    { command: 'python -c "from app.lattices import jobs; jobs.JOB_TIME_LIMIT_SECONDS=0; import uvicorn; uvicorn.run(\'app.main:app\', host=\'127.0.0.1\', port=18005)"',
      cwd: path.resolve(root, '../backend'), url: 'http://127.0.0.1:18005/docs',
      env: { DATASET_DIR: path.join(tmpdir(), `lattice-timeout-${process.pid}`), PYTHONUTF8: '1' } },
    { command: 'npm run dev -- --host 127.0.0.1 --port 15177 --strictPort', cwd: root,
      url: 'http://127.0.0.1:15177', env: { VITE_API_URL: 'http://127.0.0.1:18005/api' } },
  ],
})

