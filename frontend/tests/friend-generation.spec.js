import { expect, test } from '@playwright/test'

test('friend settings and generated zero pairs survive reload', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: '建立資料集' }).click()
  await page.getByRole('button', { name: '進階設定' }).click()
  const minimum = page.getByRole('spinbutton', { name: '好友數最小值' })
  const maximum = page.getByRole('spinbutton', { name: '好友數最大值' })
  await expect(minimum).toHaveValue('0')
  await expect(maximum).toHaveValue('3')
  await maximum.fill('0')
  const created = page.waitForResponse(response =>
    response.request().method() === 'POST' && response.url().endsWith('/api/datasets'))
  await page.getByRole('button', { name: '生成並保存小型資料集' }).click()
  const response = await created
  expect(response.status()).toBe(201)
  const { id, config } = await response.json()
  expect(config.friends).toEqual({ minimum: 0, maximum: 0 })
  await page.reload()
  await page.locator(`[data-dataset-id="${id}"]`).getByRole('button').click()
  await page.getByRole('tab', { name: '關係分析', exact: true }).click()
  await page.getByRole('tab', { name: '人物間關係' }).click()
  await expect(page.getByRole('region', { name: '人物間關係' })).toContainText('好友已生成（0 組配對）')
})
