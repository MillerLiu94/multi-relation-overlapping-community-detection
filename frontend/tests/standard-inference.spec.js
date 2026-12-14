import { expect, test } from '@playwright/test'
import { mkdir, readFile, rm, writeFile } from 'node:fs/promises'
import path from 'node:path'

import { openDatasetTab } from './dataset-helpers.js'

async function openRunForm(page) {
  const panel = page.getByRole('region', { name: 'RDFS 推論' })
  await panel.getByRole('button', { name: '開始新推論' }).click()
  return page.getByRole('dialog', { name: '開始新推論' })
}

test('researcher can submit and reopen a standard RDFS result alongside original findings', async ({ page }) => {
  const id = 'standardrdfsacceptance'
  const directory = process.env.E2E_DATASET_DIR
  const metadata = path.join(directory, id + '.json')
  const rdf = path.join(directory, id + '.ttl')
  const base = 'https://example.org/national-science/'
  await mkdir(directory, { recursive: true })
  await writeFile(metadata, JSON.stringify({
    id, created_at: '2000-01-01T00:00:00Z', config: { students: 0, teachers: 0 },
  }), { flag: 'wx' })
  try {
    await writeFile(rdf, `
      @prefix ex: <${base}> .
      @prefix alpha: <${base}alpha/> .
      @prefix beta: <${base}beta/> .
      @prefix foaf: <http://xmlns.com/foaf/0.1/> .
      ex:Alice a foaf:Person ; foaf:name "Alice" ; ex:enrolledIn ex:Course .
      alpha:Alice ex:enrolledIn alpha:Course ; foaf:name "Alice" .
      beta:Alice ex:enrolledIn beta:Course ; foaf:name "Alice" .
    `, { flag: 'wx' })
    try {
      await openDatasetTab(page, id, 'RDFS 推論')
      const panel = page.getByRole('region', { name: 'RDFS 推論' })
      const drawer = await openRunForm(page)
      await expect(drawer.getByText(/^[a-f0-9]{12}（目前版本）$/).filter({ visible: true })).toBeVisible()
      await expect(drawer.getByText('university-rdfs / 1', { exact: true }).filter({ visible: true })).toBeVisible()
      await drawer.getByText('完整版本').click()
      await expect(drawer.getByText(/^[a-f0-9]{64}$/).filter({ visible: true })).toBeVisible()
      await drawer.getByRole('button', { name: '送出標準 RDFS 工作' }).click()
      await expect(panel.getByRole('status').filter({ hasText: '已完成' })).toBeVisible()
      await expect(panel.getByRole('row').filter({ hasText: 'Alice' }).first()).toBeVisible()
      await expect(panel.getByRole('row').filter({ hasText: 'foaf:name' })).toHaveCount(0)
      const display = panel.locator('.display-mode .el-select__wrapper')
      await expect(display).toContainText('只看新增')
      await display.click()
      await page.getByRole('option', { name: '顯示全部' }).click()
      await expect(panel.getByRole('row').filter({ hasText: 'foaf:name' }).first()).toBeVisible()
      await panel.getByText('顯示完整 URI').click()
      const inferred = panel.getByRole('row').filter({ hasText: base + 'Alice' })
        .filter({ hasText: base + 'Student' })
      await expect(inferred).toContainText('標準 RDFS')
      await panel.locator('summary').filter({ hasText: '原始 RDF 驗證' }).click()
      await expect(panel.getByText('關係起點缺少必要身分').first()).toBeVisible()
      await panel.getByText('S0 原始 RDF', { exact: true }).click()
      await expect(inferred).toHaveCount(0)

      await panel.getByText('S1 標準 RDFS', { exact: true }).click()
      await panel.getByText('完整閉包', { exact: true }).click()
      await panel.getByRole('textbox', { name: '實體 URI' }).fill('Alice')
      await panel.getByRole('textbox', { name: 'RDF 屬性' }).fill('rdf-syntax-ns#type')
      await panel.locator('.filters .filter-field').nth(2).locator('.el-select__wrapper').click()
      await page.getByRole('option', { name: '標準 RDFS' }).click()
      const rows = panel.getByRole('row')
      await expect(rows.filter({ hasText: 'alpha/Alice' }).first()).toBeVisible()
      await expect(rows.filter({ hasText: 'beta/Alice' }).first()).toBeVisible()
      await expect(rows.filter({ hasText: 'enrolledIn' })).toHaveCount(0)

      await openDatasetTab(page, id, 'RDFS 推論')
      await expect(panel.getByRole('row').filter({ hasText: 'Alice' })
        .filter({ hasText: '標準 RDFS' }).first()).toBeVisible()
      await panel.getByText('工作紀錄與確切輸入').click()
      await expect(panel.getByText('僅標準 RDFS · 未使用自訂規則')).toBeVisible()
    } finally {
      await rm(rdf)
    }
  } finally {
    await rm(metadata)
  }
})

test('researcher can cancel an inference job and confirm its status after reopening', async ({ page }) => {
  const id = 'standardrdfscancel'
  const directory = process.env.E2E_DATASET_DIR
  const metadata = path.join(directory, id + '.json')
  const rdf = path.join(directory, id + '.ttl')
  await mkdir(directory, { recursive: true })
  await writeFile(metadata, JSON.stringify({
    id, created_at: '2000-01-01T00:00:00Z', config: { students: 0, teachers: 0 },
  }), { flag: 'wx' })
  try {
    await writeFile(rdf, '@prefix ex: <https://example.org/national-science/> . ex:A a ex:Student .',
      { flag: 'wx' })
    let submitted = false
    let cancelled = false
    const job = { id: 'a'.repeat(32), dataset_id: id, status: 'waiting',
      created_at: '2026-01-01T00:00:00Z', cancellation_requested: false }
    const openInference = async () => openDatasetTab(page, id, 'RDFS 推論')
    await page.route(`**/api/datasets/${id}/inference-jobs**`, async route => {
      const method = route.request().method()
      const pathname = new URL(route.request().url()).pathname
      if (method === 'POST' && pathname.endsWith('/cancel')) {
        cancelled = true
        await route.fulfill({ json: { ...job, status: 'cancelled', finished_at: '2026-01-01T00:01:00Z' } })
        return
      }
      if (method === 'POST') {
        submitted = true
        await route.fulfill({ status: 202, json: job })
        return
      }
      await route.fulfill({ json: submitted ? [{ ...job, status: cancelled ? 'cancelled' : 'running' }] : [] })
    })
    await openInference()
    const panel = page.getByRole('region', { name: 'RDFS 推論' })
    const drawer = await openRunForm(page)
    await drawer.getByRole('button', { name: '送出標準 RDFS 工作' }).click()
    await expect(panel.getByRole('status')).toContainText('執行中')
    await panel.getByRole('button', { name: '取消工作' }).click()
    await expect(panel.getByRole('status')).toContainText('已取消')
    await expect(panel.getByRole('button', { name: '取消工作' })).toHaveCount(0)

    await openInference()
    await expect(panel.getByRole('status')).toContainText('已取消')
    await expect(panel.getByRole('button', { name: '取消工作' })).toHaveCount(0)
  } finally {
    await rm(rdf)
    await rm(metadata)
  }
})

test('researcher can submit and reopen a controlled failure without exposing results', async ({ page }) => {
  const id = 'standardrdfsfailed'
  const directory = process.env.E2E_DATASET_DIR
  const metadata = path.join(directory, id + '.json')
  const rdf = path.join(directory, id + '.ttl')
  const raw = '@prefix ex: <https://example.org/national-science/> . ex:A a ex:Student .'
  await mkdir(directory, { recursive: true })
  await writeFile(metadata, JSON.stringify({
    id, created_at: '2000-01-01T00:00:00Z', config: { students: 0, teachers: 0 },
  }), { flag: 'wx' })
  try {
    await writeFile(rdf, raw, { flag: 'wx' })
    let submitted = false
    const job = { id: 'b'.repeat(32), dataset_id: id, status: 'waiting',
      created_at: '2026-01-01T00:00:00Z', cancellation_requested: false }
    const openInference = async () => openDatasetTab(page, id, 'RDFS 推論')
    await page.route(`**/api/datasets/${id}/inference-jobs**`, async route => {
      if (route.request().method() === 'POST') {
        submitted = true
        await route.fulfill({ status: 202, json: job })
      } else {
        await route.fulfill({ json: submitted ? [{ ...job, status: 'failed', reason: '受控推理失敗' }] : [] })
      }
    })
    await openInference()
    const panel = page.getByRole('region', { name: 'RDFS 推論' })
    const drawer = await openRunForm(page)
    await drawer.getByRole('button', { name: '送出標準 RDFS 工作' }).click()
    await expect(panel.getByRole('status')).toContainText('失敗')
    await expect(panel.getByRole('status')).toContainText('受控推理失敗')
    await expect(panel.getByText('工作紀錄與確切輸入')).toHaveCount(0)
    await expect(panel.getByText('S1 標準 RDFS', { exact: true })).toHaveCount(0)
    expect(await readFile(rdf, 'utf-8')).toBe(raw)

    await openInference()
    await expect(panel.getByRole('status')).toContainText('失敗')
    await expect(panel.getByText('工作紀錄與確切輸入')).toHaveCount(0)
    expect(await readFile(rdf, 'utf-8')).toBe(raw)
  } finally {
    await rm(rdf)
    await rm(metadata)
  }
})
