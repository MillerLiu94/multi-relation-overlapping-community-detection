import { expect, test } from '@playwright/test'
import { copyFile, mkdir, writeFile } from 'node:fs/promises'
import path from 'node:path'

import { openDatasetTab } from './dataset-helpers.js'

test('researcher opens completed stage weights and traces the first-round pair', async ({ page, request }) => {
  const id = 'stageWeightsAcceptance'
  const directory = process.env.E2E_DATASET_DIR
  await mkdir(directory, { recursive: true })
  await copyFile(
    new URL('../../backend/tests/fixtures/rdfs-v05/standard-acceptance.ttl', import.meta.url),
    path.join(directory, id + '.ttl'),
  )
  await writeFile(path.join(directory, id + '.json'), JSON.stringify({
    id, created_at: '2000-01-01T00:00:00Z', config: { students: 2, teachers: 1 },
  }))

  const apiRoot = process.env.E2E_API_BASE || 'http://127.0.0.1:8000'
  const base = `${apiRoot}/api/datasets/${id}`
  const historyResponse = await request.get(`${base}/history`)
  expect(historyResponse.status(), await historyResponse.text()).toBe(200)
  const history = await historyResponse.json()
  const start = async mode => {
    const response = await request.post(`${base}/inference-jobs`, {
      data: { data_version: history.current_version, schema_id: 'university-rdfs',
        schema_version: '1', mode },
    })
    expect(response.status(), await response.text()).toBe(202)
    const { id: job } = await response.json()
    await expect.poll(async () =>
      (await (await request.get(`${base}/inference-jobs/${job}`)).json()).status).toBe('completed')
    return job
  }
  const standard = await start('standard-rdfs')
  const custom = await start('rdfs-with-custom-rules')

  await openDatasetTab(page, id, 'RDFS 推論')
  await page.getByRole('button', { name: '查看正式權重' }).click()
  const panel = page.getByRole('region', { name: '單一推論階段的正式權重' })
  await expect(panel.getByText('結果涵蓋不完整')).toBeVisible()
  await expect(panel.getByText('本階段無可計權重的事實').first()).toBeVisible()
  await panel.getByText(/^資料問題/).click()
  await expect(panel.getByText(/R3 排除端點不是本階段有效人物的事實/)).toBeVisible()
  for (const [field, label] of [['第一位人物', 'A'], ['第二位人物', 'B']]) {
    await panel.getByRole('combobox', { name: field }).click()
    await page.getByRole('listbox', { name: field })
      .getByRole('option', { name: new RegExp(`^${label} ·`) }).click()
  }
  const pair = panel.getByRole('article', { name: 'A ↔ B' })
  await expect(pair.getByText('權重合計 0')).toBeVisible()
  await expect(pair.getByText('本階段未取得')).toHaveCount(4)

  await panel.getByText('S1 標準 RDFS', { exact: true }).click()
  await expect(pair.getByText('權重合計 5')).toBeVisible()
  await pair.getByText('R4 血緣').click()
  await expect(pair.getByText(/biologicalSiblingOf/)).toBeVisible()
  await expect(pair.getByText('原始 RDF', { exact: true })).toBeVisible()

  await panel.getByText('S2 規則後 RDFS', { exact: true }).click()
  await expect(pair.getByText('權重合計 8')).toBeVisible()
  await pair.getByText('R1 共同修課').click()
  await expect(pair.getByText(/Course1/).first()).toBeVisible()

  await page.locator('.job-select .el-select__wrapper').click()
  await page.getByRole('listbox', { name: '推論工作' })
    .getByRole('option', { name: new RegExp(standard.slice(0, 8)) }).click()
  await page.getByRole('button', { name: '查看正式權重' }).click()
  await expect(panel.getByText('S1 標準 RDFS', { exact: true })).toBeVisible()
  await expect(panel.getByText('S2 規則後 RDFS', { exact: true })).toHaveCount(0)
  await page.getByRole('button', { name: '並排比較正式權重' }).click()
  const comparison = page.getByRole('region', { name: '並排比較推論階段權重' })
  await expect(comparison.getByText('S0 原始 RDF → S1 標準 RDFS')).toBeVisible()
  await expect(comparison.getByRole('button', { name: 'S0 原始 RDF' })).toHaveAttribute('aria-pressed', 'true')
  await expect(comparison.getByRole('row', { name: /R4 血緣/ }).getByRole('cell')).toHaveText(['2', '0'])
  const stageCards = comparison.locator('.stage-result')
  const s0Position = await stageCards.nth(0).boundingBox()
  const s1Position = await stageCards.nth(1).boundingBox()
  expect(s1Position.x).toBeGreaterThan(s0Position.x)
  for (const [field, label] of [['第一位人物', 'A'], ['第二位人物', 'B']]) {
    await comparison.getByRole('combobox', { name: field }).click()
    await page.getByRole('listbox', { name: field })
      .getByRole('option', { name: new RegExp(`^${label} ·`) }).click()
  }
  await expect(comparison.getByRole('article', { name: 'A ↔ B' }).first()
    .getByText('權重合計 0')).toBeVisible()
  await expect(comparison.getByRole('article', { name: 'A ↔ B' }).last()
    .getByText('權重合計 5')).toBeVisible()
  await expect(page.getByRole('region', { name: '推論結果' })).toBeVisible()
  await page.getByRole('tab', { name: '多重關係分析' }).click()
  await expect(page.getByRole('button', { name: '下載分析 JSON' })).toBeEnabled()
})
