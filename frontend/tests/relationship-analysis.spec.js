import { expect, test } from '@playwright/test'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'

const id = 'sec3researchfixture'
const directory = process.env.E2E_DATASET_DIR
const ttl = `
@prefix ex: <https://example.org/national-science/> .
@prefix foaf: <http://xmlns.com/foaf/0.1/> .
@prefix rel: <http://purl.org/vocab/relationship/> .
@prefix aiiso: <http://purl.org/vocab/aiiso/schema#> .
ex:alice a foaf:Person, ex:Student ; foaf:name "Alice" ;
  ex:enrolledIn ex:course1, ex:course2 ; rel:friendOf ex:bob ; ex:bloodRelatedTo ex:bob .
ex:bob a foaf:Person, ex:Student ; foaf:name "Bob" ;
  ex:enrolledIn ex:course1, ex:course2 ; ex:biologicalParentOf ex:alice .
ex:course1 a aiiso:Course ; foaf:name "資料結構" .
ex:course2 a aiiso:Course ; foaf:name "人工智慧" .
ex:club a foaf:Group ; foaf:member ex:alice, ex:bob .
`

test('Sec3 shows evidence and incomplete coverage, saves weights, and exports the selected versions', async ({ page }) => {
  await mkdir(directory, { recursive: true })
  const rdf = path.join(directory, `${id}.ttl`)
  await writeFile(path.join(directory, `${id}.json`), JSON.stringify({
    id, created_at: '2000-01-01T00:00:00Z', generator_version: '1.3.1',
    generation_status: { friends: 'generated' }, config: { students: 2, teachers: 0, seed: 42 },
  }), { flag: 'wx' })
  await writeFile(rdf, ttl, { flag: 'wx' })
  await page.goto('/')
  const initial = page.waitForResponse(response =>
    new URL(response.url()).pathname.endsWith(`/${id}/relationship-analysis`))
  await page.locator(`[data-dataset-id="${id}"]`).getByRole('button').click()
  await page.getByRole('tab', { name: '關係分析', exact: true }).click()
  await page.getByRole('tab', { name: '多重關係分析' }).click()
  const { data_version: originalVersion } = await (await initial).json()
  const panel = page.getByRole('region', { name: '多重關係分析' })
  await expect(panel.getByText('分析未完整', { exact: true })).toBeVisible()
  await expect(panel.getByText(/血緣（尚未生成）/)).toBeVisible()
  const coverage = panel.getByRole('region', { name: '逐類配對判讀' })
  await expect(coverage.getByText('R1 共同修課')).toBeVisible()
  await expect(coverage.getByText('未列配對判為 0').first()).toBeVisible()
  await expect(coverage.getByText('未列配對保留未知').first()).toBeVisible()
  await expect(panel.locator('.el-loading-mask')).toBeHidden()
  const dataSelect = panel.getByLabel('資料版本')
  await expect(panel).toContainText('共 4 筆分析關係')
  const list = panel.getByRole('region', { name: '人物配對與證據' })
  await list.locator('.analysis-filter .el-select__wrapper').click()
  await page.getByRole('option', { name: /^R1 / }).click()
  await expect(list.getByText('資料結構', { exact: true })).toBeVisible()
  await expect(list.getByText('人工智慧', { exact: true })).toBeVisible()
  await list.locator('.analysis-filter .el-select__wrapper').click()
  await page.getByRole('option', { name: /^R4 / }).click()
  const parentEvidence = list.locator('.evidence-list li').filter({ hasText: '生物學父母' })
  await parentEvidence.locator('summary').click()
  await expect(parentEvidence.getByText('Bob → Alice')).toBeVisible()

  await panel.getByRole('button', { name: '另存權重版本' }).click()
  const r4Input = panel.getByRole('spinbutton', { name: 'R4 血緣權重' })
  await r4Input.fill('0')
  await panel.getByRole('button', { name: '保存權重' }).click()
  await expect(panel.getByText('四種關係的權重都須填入有限正數。')).toBeVisible()
  await r4Input.fill('8.5')
  const weightResponse = page.waitForResponse(response =>
    response.request().method() === 'POST' && response.url().endsWith('/api/relationship-weights'))
  await panel.getByRole('button', { name: '保存權重' }).click()
  const { id: savedVersion } = await (await weightResponse).json()
  await expect(list.getByText('權重 8.5')).toBeVisible()
  expect(savedVersion).toMatch(/^weights-v1-[0-9a-f]{64}$/)
  expect(await readFile(rdf, 'utf8')).toBe(ttl)

  await writeFile(rdf, ttl.replace('ex:enrolledIn ex:course1, ex:course2 ; ex:biologicalParentOf', 'ex:biologicalParentOf'))
  await panel.getByRole('button', { name: '重新讀取最新資料' }).click()
  await expect(panel).toContainText('共 3 筆分析關係')
  await panel.locator('.analysis-version .el-select__wrapper').click()
  await page.getByRole('option', { name: originalVersion.slice(0, 12), exact: true }).click()
  await expect(panel).toContainText('共 4 筆分析關係')
  const download = page.waitForEvent('download')
  await panel.getByRole('button', { name: '下載分析 JSON' }).click()
  const exported = JSON.parse(await readFile(await (await download).path(), 'utf8'))
  expect(exported.data_version).toBe(originalVersion)
  expect(exported.weight_profile.id).toBe(savedVersion)
  expect(exported.coverage.R4).toBe('not_generated')
  expect(exported.absence_interpretation.R4).toBe('unknown')
  expect(exported.binary_relations.absence_interpretation).toEqual(exported.absence_interpretation)
  expect(exported.binary_relations.pairs.R4).toHaveLength(1)
  expect(exported.relationships.find(row => row.type === 'R4').weight).toBe(8.5)

  await page.reload()
  await page.locator(`[data-dataset-id="${id}"]`).getByRole('button').click()
  await page.getByRole('tab', { name: '關係分析', exact: true }).click()
  await page.getByRole('tab', { name: '多重關係分析' }).click()
  await panel.locator('.weight-version .el-select__wrapper').click()
  await page.getByRole('option', { name: savedVersion.slice(11, 23), exact: true }).click()
  await expect(panel).toContainText('8.5')
  await page.setViewportSize({ width: 375, height: 812 })
  await expect(panel.getByRole('button', { name: '下載分析 JSON' })).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375)
})
