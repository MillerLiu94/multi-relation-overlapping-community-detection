import { expect, test } from '@playwright/test'
import { mkdir, rm, writeFile } from 'node:fs/promises'
import path from 'node:path'

test('researcher can inspect S2 and all shared-participation evidence', async ({ page }) => {
  const id = 'customrdfsacceptance'
  const directory = process.env.E2E_DATASET_DIR
  const metadata = path.join(directory, id + '.json')
  const rdf = path.join(directory, id + '.ttl')
  const base = 'https://example.org/national-science/'
  await mkdir(directory, { recursive: true })
  await writeFile(metadata, JSON.stringify({ id, created_at: '2000-01-01T00:00:00Z',
    config: { students: 0, teachers: 0 } }), { flag: 'wx' })
  try {
    await writeFile(rdf, `@prefix ex: <${base}> .
      @prefix foaf: <http://xmlns.com/foaf/0.1/> .
      ex:Alice foaf:name "Alice" ; ex:enrolledIn ex:Course1, ex:Course2 .
      ex:Bob foaf:name "Bob" ; ex:enrolledIn ex:Course1, ex:Course2 .
      ex:Club1 a foaf:Group ; foaf:name "Club One" ; foaf:member ex:Alice, ex:Bob .
      ex:Club2 a foaf:Group ; foaf:name "Club Two" ; foaf:member ex:Alice, ex:Bob .
    `, { flag: 'wx' })
    const openInference = async () => {
      await page.locator(`[data-dataset-id="${id}"]`).getByRole('button').click()
      await page.getByRole('tab', { name: 'RDFS 推論' }).click()
    }
    await page.goto('/')
    await openInference()
    const panel = page.getByRole('region', { name: 'RDFS 推論' })
    await panel.locator('.el-form-item').filter({ hasText: '推論模式' })
      .locator('.el-select__wrapper').click()
    await page.getByRole('option', { name: 'RDFS 加自訂規則' }).click()
    await panel.getByRole('button', { name: '送出 RDFS 加自訂規則工作' }).click()
    await expect(panel.getByRole('status').filter({ hasText: '已完成' })).toBeVisible()
    const evidence = panel.getByRole('region', { name: '共同參與證據' })
    await expect(evidence.getByRole('row').filter({ hasText: 'R1' })).toContainText('Course1')
    await expect(evidence.getByRole('row').filter({ hasText: 'R1' })).toContainText('Course2')
    await expect(evidence.getByRole('row').filter({ hasText: 'R2' })).toContainText('Club One')
    await expect(evidence.getByRole('row').filter({ hasText: 'R2' })).toContainText('Club Two')
    await panel.getByText('S2 規則後 RDFS', { exact: true }).click()
    await panel.getByRole('textbox', { name: 'RDF 屬性' }).fill('sharedCourseWith')
    await panel.locator('.filters .el-select__wrapper').click()
    await page.getByRole('option', { name: '自訂規則' }).click()
    await expect(panel.locator('[aria-label="推論三元組"] .el-table__row')
      .filter({ hasText: 'sharedCourseWith' })).toHaveCount(2)
    await panel.getByText('工作紀錄與確切輸入').click()
    await expect(panel.getByText('RDFS 加自訂規則 · shared-participation-v2', { exact: true })).toBeVisible()
    await page.reload()
    await openInference()
    await expect(evidence.getByRole('row').filter({ hasText: 'R1' })).toContainText('Course2')
    await panel.getByText('工作紀錄與確切輸入').click()
    await expect(panel.getByText('RDFS 加自訂規則 · shared-participation-v2', { exact: true })).toBeVisible()
  } finally {
    await rm(rdf)
    await rm(metadata)
  }
})
