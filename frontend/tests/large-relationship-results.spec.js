import { expect, test } from '@playwright/test'
import { mkdir, rm, writeFile } from 'node:fs/promises'
import path from 'node:path'

const id = 'largeRelationshipTicket07'
const dataDir = process.env.E2E_DATASET_DIR
const personTriples = Array.from({ length: 36 }, (_, index) => {
  const suffix = String(index).padStart(2, '0')
  const name = index < 2 ? '同名人物' : `研究者 ${index}`
  return `<https://example.org/national-science/person/large-${suffix}> a foaf:Person ; foaf:name "${name}" ; ex:enrolledIn ex:largeCourse .`
}).join('\n')
const turtle = `
@prefix ex: <https://example.org/national-science/> .
@prefix foaf: <http://xmlns.com/foaf/0.1/> .
@prefix aiiso: <http://purl.org/vocab/aiiso/schema#> .
ex:largeCourse a aiiso:Course ; foaf:name "大型共同課程" .
${personTriples}
`

test('large relationship results are complete, paged, identifiable, and keep all six tables', async ({ page }) => {
  if (!dataDir) throw new Error('E2E_DATASET_DIR must point to an isolated test dataset directory')
  const metadataPath = path.join(dataDir, `${id}.json`)
  const turtlePath = path.join(dataDir, `${id}.ttl`)
  await mkdir(dataDir, { recursive: true })
  await writeFile(metadataPath, JSON.stringify({ id, created_at: '2000-01-01T00:00:00Z',
    generator_version: '1.1.1', config: { students: 36, teachers: 0 } }), { flag: 'wx' })
  try {
    await writeFile(turtlePath, turtle, { flag: 'wx' })
    try {
      await page.goto('/')
      await page.locator(`[data-dataset-id="${id}"]`).getByRole('button').click()
      await page.getByRole('tab', { name: '關係分析', exact: true }).click()
      await page.getByRole('tab', { name: '互動關係圖' }).click()
      const canvas = page.getByTestId('relationship-graph')
      await expect(canvas).toHaveAttribute('data-edges', '500')
      await expect(canvas).toHaveAttribute('data-total-edges', '666')
      await expect(page.getByRole('note')).toContainText('圖形僅繪製前 500 / 666 條關係')
      await page.getByRole('button', { name: '人物間關係清單' }).click()

      const panel = page.getByRole('region', { name: '人物間關係' })
      await expect(panel).toContainText('共 630 筆關係')
      const homonyms = panel.locator('.relationship-item').first()
      await expect(homonyms.getByRole('heading', { name: '同名人物 ↔ 同名人物' })).toBeVisible()
      await expect(homonyms).toContainText('large-00')
      await expect(homonyms).toContainText('large-01')
      await expect(panel).toContainText('大型共同課程')
      const pageInput = panel.locator('.el-pagination__editor input')
      await pageInput.fill('26')
      await pageInput.press('Enter')
      await expect(panel.locator('.relationship-item')).toHaveCount(5)
      await expect(panel.getByRole('heading', { name: '研究者 34 ↔ 研究者 35' })).toBeVisible()

      await page.getByRole('tab', { name: '關係分析', exact: true }).click()
      await page.getByRole('tab', { name: '互動關係圖' }).click()
      await page.getByRole('button', { name: '六張二元表' }).click()
      await expect(page.locator('.browse-panel .el-tabs--card .el-tabs__item')).toHaveCount(6)
      await expect(page.getByRole('tab', { name: '社團參與關係' })).toBeVisible()
    } finally {
      await rm(turtlePath)
    }
  } finally {
    await rm(metadataPath)
  }
})
