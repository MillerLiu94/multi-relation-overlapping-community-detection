import { expect, test } from '@playwright/test'
import { mkdir, rm, writeFile } from 'node:fs/promises'
import path from 'node:path'

const id = 'legacysharedcoursetest'
const dataDir = process.env.E2E_DATASET_DIR
const turtle = `
@prefix ex: <https://example.org/national-science/> .
@prefix foaf: <http://xmlns.com/foaf/0.1/> .
@prefix aiiso: <http://purl.org/vocab/aiiso/schema#> .
ex:a a foaf:Person, ex:Student, ex:Teacher ; foaf:name "Alice" ; ex:enrolledIn ex:c1, ex:c2, ex:c3 .
ex:b a foaf:Person, ex:Student ; foaf:name "Bob" ; ex:enrolledIn ex:c2, ex:c1 .
ex:c a foaf:Person, ex:Student ; foaf:name "Carol" ; ex:enrolledIn ex:c3 .
ex:t a foaf:Person, ex:Teacher ; foaf:name "Teacher" ; ex:teachesCourse ex:c1 .
ex:solo a foaf:Person, ex:Student ; foaf:name "Solo" ; ex:enrolledIn ex:c4 .
ex:c1 a aiiso:Course ; foaf:name "Course One" .
ex:c2 a aiiso:Course ; foaf:name "Course Two" .
ex:c3 a aiiso:Course ; foaf:name "Course Three" .
ex:c4 a aiiso:Course ; foaf:name "Solo Course" .
`

test('legacy source data produces shared-course relations and current evidence in the browser', async ({ page }) => {
  if (!dataDir) throw new Error('E2E_DATASET_DIR must point to the isolated test dataset directory')
  const metadataPath = path.join(dataDir, `${id}.json`)
  const turtlePath = path.join(dataDir, `${id}.ttl`)
  await mkdir(dataDir, { recursive: true })
  // Exclusive writes protect any pre-existing files, even if the test directory was misconfigured.
  await writeFile(metadataPath, JSON.stringify({ id, created_at: '2000-01-01T00:00:00Z',
    generator_version: '1.1.1', config: { students: 4, teachers: 2 } }), { flag: 'wx' })
  try {
    await writeFile(turtlePath, turtle, { flag: 'wx' })
    try {
      await page.goto('/')
      await page.locator(`[data-dataset-id="${id}"]`).getByRole('button').click()
      await page.getByRole('tab', { name: '關係分析', exact: true }).click()
      await page.getByRole('tab', { name: '人物間關係' }).click()
      const panel = page.getByRole('region', { name: '人物間關係' })
      await expect(panel.getByRole('heading', { name: 'Alice ↔ Bob' })).toBeVisible()
      await expect(panel.getByRole('heading', { name: 'Alice ↔ Carol' })).toBeVisible()
      await expect(panel.locator('.relationship-item')).toHaveCount(2)
      const pair = panel.locator('.relationship-item').filter({ hasText: 'Alice ↔ Bob' })
      await expect(pair).toContainText('共同修課 · 共同參與關係')
      await expect(pair).toContainText('Course One')
      await expect(pair).toContainText('Course Two')
      await expect(panel.locator('.relationship-item').filter({ hasText: 'Alice ↔ Carol' })).toContainText('Course Three')
      await expect(panel).not.toContainText('Teacher ↔')
      await expect(panel).not.toContainText('Solo ↔')
      await expect(panel).toContainText('shared-participation-v1')
      await expect(panel).toContainText('資料記錄的原規則版本：未知')
      await expect(panel).toContainText('好友尚未生成；血緣尚未生成')

      // Change the stored RDF and let the real API recompute, without a mocked response.
      await writeFile(turtlePath, turtle.replace('ex:c2, ex:c1', 'ex:c1'))
      await panel.getByRole('button', { name: '重新計算' }).click()
      await expect(pair).toContainText('Course One')
      await expect(pair).not.toContainText('Course Two')
      await expect(panel.locator('.relationship-item')).toHaveCount(2)
    } finally {
      await rm(turtlePath)
    }
  } finally {
    await rm(metadataPath)
  }
})
