import { expect, test } from '@playwright/test'
import { mkdir, rm, writeFile } from 'node:fs/promises'
import path from 'node:path'

const id = 'legacysharedcommunitytest'
const dataDir = process.env.E2E_DATASET_DIR
const turtle = `
@prefix ex: <https://example.org/national-science/> .
@prefix foaf: <http://xmlns.com/foaf/0.1/> .
@prefix aiiso: <http://purl.org/vocab/aiiso/schema#> .
ex:a a foaf:Person ; foaf:name "Alice" ; ex:enrolledIn ex:c .
ex:b a foaf:Person ; foaf:name "Bob" ; ex:enrolledIn ex:c .
ex:solo a foaf:Person ; foaf:name "Solo" .
ex:c a aiiso:Course ; foaf:name "Course" .
ex:g1 a foaf:Group ; foaf:name "Club One" ; foaf:member ex:a, ex:b .
ex:g2 a foaf:Group ; foaf:name "Club Two" ; foaf:member ex:b, ex:a .
ex:g3 a foaf:Group ; foaf:name "Solo Club" ; foaf:member ex:solo .
`

test('legacy dataset shows shared community evidence alongside shared courses', async ({ page }) => {
  if (!dataDir) throw new Error('E2E_DATASET_DIR must point to the isolated test dataset directory')
  const metadataPath = path.join(dataDir, `${id}.json`)
  const turtlePath = path.join(dataDir, `${id}.ttl`)
  await mkdir(dataDir, { recursive: true })
  await writeFile(metadataPath, JSON.stringify({ id, created_at: '2000-01-01T00:00:00Z',
    generator_version: '1.1.1', config: { students: 3, teachers: 0 } }), { flag: 'wx' })
  try {
    await writeFile(turtlePath, turtle, { flag: 'wx' })
    try {
      await page.goto('/')
      await page.locator(`[data-dataset-id="${id}"]`).getByRole('button').click()
      await page.getByRole('tab', { name: '關係分析', exact: true }).click()
      await page.getByRole('tab', { name: '人物間關係' }).click()
      const panel = page.getByRole('region', { name: '人物間關係' })
      const pair = panel.locator('.relationship-item').filter({ hasText: 'Alice ↔ Bob' })
      await expect(pair).toHaveCount(2)
      const community = pair.filter({ hasText: '共同社團 · 共同參與關係' })
      const course = pair.filter({ hasText: '共同修課 · 共同參與關係' })
      await expect(community).toContainText('共同社團證據')
      await expect(community).toContainText('Club One')
      await expect(community).toContainText('Club Two')
      await expect(community).not.toContainText('Course')
      await expect(course).toContainText('共同課程證據')
      await expect(course).toContainText('Course')
      await expect(panel).not.toContainText('Solo ↔')
      await expect(panel).not.toContainText('好友關係')

      await writeFile(turtlePath, turtle.replace('foaf:member ex:b, ex:a', 'foaf:member ex:a'))
      await panel.getByRole('button', { name: '重新計算' }).click()
      await expect(community).toContainText('Club One')
      await expect(community).not.toContainText('Club Two')
      await expect(course).toContainText('Course')
      await page.getByRole('tab', { name: '資料瀏覽', exact: true }).click()
      await page.getByRole('tab', { name: '六張二元表' }).click()
      await page.getByRole('tab', { name: '社團參與關係', exact: true }).click()
      await expect(page.locator('.table-panel:visible .matrix-axes')).toContainText('列：人物')
      await expect(page.locator('.table-panel:visible .matrix-axes')).toContainText('欄：社團')
    } finally {
      await rm(turtlePath)
    }
  } finally {
    await rm(metadataPath)
  }
})
