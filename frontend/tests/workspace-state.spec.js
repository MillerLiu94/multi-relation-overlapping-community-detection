import { expect, test } from '@playwright/test'

async function createDataset(request, seed) {
  const response = await request.post('/api/datasets', { data: { seed } })
  expect(response.status()).toBe(201)
  return (await response.json()).id
}

const row = (page, id) => page.locator(`[data-dataset-id="${id}"]`)
const heading = (page, id) => page.getByText(`資料集 ${id.slice(0, 8)}`, { exact: true })

test('a successful deletion leaves the workspace usable when refreshing the catalog fails', async ({
  page, request,
}) => {
  const fallback = await createDataset(request, 71)
  const selected = await createDataset(request, 72)
  let deleted = false
  await page.route('**/api/datasets', route => deleted
    ? route.fulfill({ status: 503, json: { detail: '暫時無法更新資料集清單' } })
    : route.continue())
  await page.route(`**/api/datasets/${selected}`, async route => {
    if (route.request().method() !== 'DELETE') return route.continue()
    const response = await route.fetch()
    deleted = response.ok()
    await route.fulfill({ response })
  })
  await page.goto('/')
  await row(page, selected).getByRole('button').click()
  await expect(heading(page, selected)).toBeVisible()
  await page.getByRole('button', { name: '管理資料集' }).click()
  await row(page, selected).locator('.el-checkbox').click()
  await page.getByRole('button', { name: '刪除選取（1）' }).click()
  await page.getByRole('button', { name: '刪除', exact: true }).click()

  await expect(row(page, selected)).toHaveCount(0)
  await expect(heading(page, fallback)).toBeVisible()
})

test('a late snapshot error does not replace a newer selection', async ({ page, request }) => {
  const id = await createDataset(request, 73)
  const older = 'a'.repeat(64)
  const newer = 'b'.repeat(64)
  const path = `**/api/datasets/${id}/versions`
  let releaseOlder
  const pendingOlder = new Promise(resolve => { releaseOlder = resolve })
  await page.route(`**/api/datasets/${id}/history`, route => route.fulfill({
    json: { current_version: newer, versions: [older, newer], history: [] },
  }))
  await page.route(`${path}/${older}`, async route => {
    await pendingOlder
    await route.fulfill({ status: 404, json: { detail: '較早的版本已不存在' } })
  })
  await page.route(`${path}/${newer}`, route => route.fulfill({
    json: { version: newer, turtle: '# 最新 RDF 快照' },
  }))
  await page.goto('/')
  await row(page, id).getByRole('button').click()
  await page.getByRole('tab', { name: '版本歷史' }).click()
  const select = page.getByRole('combobox', { name: '查看資料版本' })

  let olderResponse
  try {
    const olderRequested = page.waitForRequest(`${path}/${older}`)
    await select.click()
    await page.getByRole('option', { name: `${older} 舊版本` }).click()
    await olderRequested
    await select.click()
    await page.getByRole('option', { name: `${newer} 目前版本` }).click()
    await expect(page.getByText('# 最新 RDF 快照')).toBeVisible()
    olderResponse = page.waitForResponse(`${path}/${older}`)
  } finally {
    releaseOlder()
  }

  await (await olderResponse).finished()
  await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))))
  await expect(page.getByText('較早的版本已不存在')).toHaveCount(0)
  await expect(page.getByText('# 最新 RDF 快照')).toBeVisible()
})
