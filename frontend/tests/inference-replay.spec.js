import { expect, test } from '@playwright/test'
import { mkdir, rm, writeFile } from 'node:fs/promises'
import path from 'node:path'

test('researcher can replay a completed inference job and inspect graph equivalence', async ({ page }) => {
  const id = 'inferenceReplayAcceptance'
  const directory = process.env.E2E_DATASET_DIR
  const metadata = path.join(directory, id + '.json')
  const rdf = path.join(directory, id + '.ttl')
  await mkdir(directory, { recursive: true })
  await writeFile(metadata, JSON.stringify({ id, created_at: '2000-01-01T00:00:00Z',
    config: { students: 0, teachers: 0 } }), { flag: 'wx' })
  try {
    await writeFile(rdf, `@prefix ex: <https://example.org/national-science/> .
      ex:Alice ex:enrolledIn ex:Course ; ex:note [ ex:label "blank node" ] .`, { flag: 'wx' })
    const openInference = async () => {
      await page.locator(`[data-dataset-id="${id}"]`).getByRole('button').click()
      await page.getByRole('tab', { name: 'RDFS 推論' }).click()
    }
    await page.goto('/')
    await openInference()
    const panel = page.getByRole('region', { name: 'RDFS 推論' })
    await panel.getByRole('button', { name: '送出標準 RDFS 工作' }).click()
    await expect(panel.getByRole('status').filter({ hasText: '已完成' })).toBeVisible()
    await panel.getByRole('button', { name: '重跑此工作' }).click()
    await expect(panel.getByRole('status').filter({ hasText: '已完成' })).toBeVisible()
    await expect(panel.getByRole('alert')).toContainText('S0 等價')
    await expect(panel.getByRole('alert')).toContainText('S1 等價')
    await panel.getByText('工作紀錄與確切輸入').click()
    await expect(panel.getByText('重跑來源工作 ID')).toBeVisible()
  } finally {
    await rm(rdf)
    await rm(metadata)
  }
})
