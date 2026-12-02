import { expect, test } from '@playwright/test'

test('a real timed-out job stops and publishes no partial lattice', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: '建立資料集' }).click()
  const created = page.waitForResponse(response => response.url().endsWith('/api/datasets') && response.request().method() === 'POST')
  await page.getByRole('button', { name: '生成並保存小型資料集' }).click()
  const dataset = await (await created).json()
  await page.getByRole('tab', { name: '資料檢查' }).click()
  await page.getByRole('button', { name: '重新檢查資料' }).click()
  await expect(page.getByText('通過檢查', { exact: true })).toBeVisible()
  await page.getByRole('tab', { name: '初始概念格' }).click()
  await page.getByRole('button', { name: '建立初始概念格' }).click()
  await expect(page.getByText('工作狀態：超過計算上限而停止', { exact: false })).toBeVisible()
  await expect(page.getByText('原因：計算超過 0 秒上限，未產生完整結果。')).toBeVisible()
  const response = await page.request.get(`http://127.0.0.1:18005/api/datasets/${dataset.id}/lattices`)
  expect(await response.json()).toBeNull()
})
