import { expect, test } from '@playwright/test'
import { mkdir, writeFile } from 'node:fs/promises'
import path from 'node:path'

test('blood settings and generated zero pairs survive reload', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: '建立資料集' }).click()
  await page.getByRole('button', { name: '進階設定' }).click()
  const minimum = page.getByRole('spinbutton', { name: '血緣數最小值' })
  const maximum = page.getByRole('spinbutton', { name: '血緣數最大值' })
  await expect(minimum).toHaveValue('0')
  await expect(maximum).toHaveValue('2')
  await maximum.fill('0')
  const created = page.waitForResponse(response =>
    response.request().method() === 'POST' && response.url().endsWith('/api/datasets'))
  await page.getByRole('button', { name: '生成並保存小型資料集' }).click()
  const response = await created
  expect(response.status()).toBe(201)
  const { id, config } = await response.json()
  expect(config.blood).toEqual({ minimum: 0, maximum: 0 })
  await page.reload()
  await page.locator(`[data-dataset-id="${id}"]`).getByRole('button').click()
  await page.getByRole('tab', { name: '關係分析', exact: true }).click()
  await page.getByRole('tab', { name: '人物間關係' }).click()
  await expect(page.getByRole('region', { name: '人物間關係' })).toContainText('血緣已生成（0 組配對）')
})

test('blood summary counts unique pairs with general or specific blood relationships', async ({ page }) => {
  const id = 'bloodsummaryfixture'
  const directory = process.env.E2E_DATASET_DIR
  await mkdir(directory, { recursive: true })
  await writeFile(path.join(directory, `${id}.json`), JSON.stringify({
    id, created_at: '2000-01-01T00:00:00Z', generator_version: '1.5.0',
    generation_status: { blood: 'generated' }, config: { students: 4, teachers: 0 },
  }), { flag: 'wx' })
  await writeFile(path.join(directory, `${id}.ttl`), `
@prefix ex: <https://example.org/national-science/> .
@prefix foaf: <http://xmlns.com/foaf/0.1/> .
ex:a a foaf:Person ; foaf:name "Alice" ; ex:bloodRelatedTo ex:b .
ex:b a foaf:Person ; foaf:name "Bob" ; ex:biologicalSiblingOf ex:a .
ex:c a foaf:Person ; foaf:name "Carol" ; ex:biologicalParentOf ex:a ; ex:bloodRelatedTo ex:d .
ex:d a foaf:Person ; foaf:name "David" .
`, { flag: 'wx' })

  await page.goto('/')
  await page.locator(`[data-dataset-id="${id}"]`).getByRole('button').click()
  await page.getByRole('tab', { name: '關係分析', exact: true }).click()
  await page.getByRole('tab', { name: '人物間關係' }).click()
  const panel = page.getByRole('region', { name: '人物間關係' })
  const siblings = panel.locator('.relationship-item').filter({ hasText: 'Alice ↔ Bob' })
  await expect(siblings).toHaveCount(1)
  await expect(siblings).toContainText('生物學手足 · 血緣')
  await expect(panel).toContainText('血緣已生成（3 組配對）', { timeout: 5000 })
})
