import { expect, test } from '@playwright/test'
import { mkdir, rm, writeFile } from 'node:fs/promises'
import path from 'node:path'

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
      const openInference = async () => {
        await page.locator(`[data-dataset-id="${id}"]`).getByRole('button').click()
        await page.getByRole('tab', { name: 'RDFS 推論' }).click()
      }
      await page.goto('/')
      await openInference()
      const panel = page.getByRole('region', { name: 'RDFS 推論' })
      await expect(panel.getByText(/^[a-f0-9]{64}$/).filter({ visible: true })).toBeVisible()
      await expect(panel.getByText('university-rdfs / 1', { exact: true }).filter({ visible: true })).toBeVisible()
      await panel.getByRole('button', { name: '送出標準 RDFS 工作' }).click()
      await expect(panel.getByRole('status').filter({ hasText: '已完成' })).toBeVisible()
      const inferred = panel.getByRole('row').filter({ hasText: base + 'Alice' })
        .filter({ hasText: base + 'Student' })
      await expect(inferred).toContainText('標準 RDFS')
      await expect(panel.getByText('關係起點缺少必要身分').first()).toBeVisible()
      await panel.getByText('S0 原始 RDF', { exact: true }).click()
      await expect(inferred).toHaveCount(0)

      await panel.getByText('S1 標準 RDFS', { exact: true }).click()
      await panel.getByText('完整閉包', { exact: true }).click()
      await panel.getByRole('textbox', { name: '實體 URI' }).fill('Alice')
      await panel.getByRole('textbox', { name: 'RDF 屬性' }).fill('rdf-syntax-ns#type')
      await panel.locator('.filters .el-select__wrapper').click()
      await page.getByRole('option', { name: '標準 RDFS' }).click()
      const rows = panel.getByRole('row')
      await expect(rows.filter({ hasText: 'alpha/Alice' }).first()).toBeVisible()
      await expect(rows.filter({ hasText: 'beta/Alice' }).first()).toBeVisible()
      await expect(rows.filter({ hasText: 'enrolledIn' })).toHaveCount(0)

      await page.reload()
      await openInference()
      await expect(inferred).toContainText('標準 RDFS')
      await panel.getByText('工作紀錄與確切輸入').click()
      await expect(panel.getByText('僅標準 RDFS · 未使用自訂規則')).toBeVisible()
    } finally {
      await rm(rdf)
    }
  } finally {
    await rm(metadata)
  }
})
