import { expect, test } from '@playwright/test'

test('researcher can generate, inspect, and render a dataset', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: '資料集庫' }).click()
  await page.getByTestId('create-dataset').click()
  const created = page.waitForResponse(response =>
    response.request().method() === 'POST' && response.url().endsWith('/api/datasets'))
  await page.getByRole('button', { name: '生成並保存小型資料集' }).click()
  const response = await created
  expect(response.status()).toBe(201)
  const { id } = await response.json()
  await expect(page.getByText(`資料集 ${id.slice(0, 8)}`, { exact: true })).toBeVisible()

  await page.locator('.entity-item').first().click()
  await expect(page.locator('.property-card')).toBeVisible()

  await page.getByRole('tab', { name: '六張二元表' }).click()
  await expect(page.locator('.table-heading h3').first()).toHaveText('人物形式脈絡')
  await page.getByRole('tab', { name: '互動關係圖' }).click()
  await expect(page.getByTestId('relationship-graph'))
    .toHaveAttribute('data-ready', 'true')
})
