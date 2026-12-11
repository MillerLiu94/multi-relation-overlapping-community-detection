import { expect, test } from '@playwright/test'

const fields = [
  ['人物興趣', 6, 3], ['人物專長', 5, 2], ['課程領域', 6, 2],
  ['課程教學型態', 3, 2], ['社團主題', 6, 2], ['社團活動特徵', 4, 2],
]

test('attribute inputs retain their defaults and limit both ends to candidate capacity', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: '資料集庫' }).click()
  await page.getByTestId('create-dataset').click()
  await page.getByRole('button', { name: '進階設定' }).click()
  for (const [index, [, capacity, maximum]] of fields.entries()) {
    const inputs = page.locator('.range-row').nth(index).getByRole('spinbutton')
    await expect(inputs.nth(0)).toHaveValue('1')
    await expect(inputs.nth(1)).toHaveValue(String(maximum))
    for (const input of await inputs.all()) {
      await expect(input).toHaveAttribute('min', '0', { timeout: 1000 })
      await expect(input).toHaveAttribute('max', String(capacity), { timeout: 1000 })
      await input.fill('-1')
      await input.blur()
      await expect(input).toHaveValue('0')
      await input.fill(String(capacity + 1))
      await input.blur()
      await expect(input).toHaveValue(String(capacity))
    }
  }
})

test('each attribute explains reversed or missing bounds and prevents submission', async ({ page }) => {
  let submissions = 0
  page.on('request', request => {
    if (request.method() === 'POST' && request.url().endsWith('/api/datasets')) submissions += 1
  })
  await page.goto('/')
  await page.getByRole('button', { name: '資料集庫' }).click()
  await page.getByTestId('create-dataset').click()
  await page.getByRole('button', { name: '進階設定' }).click()
  const submit = page.getByRole('button', { name: '生成並保存小型資料集' })
  for (const [index, [label, , maximum]] of fields.entries()) {
    const inputs = page.locator('.range-row').nth(index).getByRole('spinbutton')
    await inputs.nth(0).fill(String(maximum + 1))
    await inputs.nth(0).blur()
    await expect(page.getByRole('alert').filter({ hasText: label })).toContainText('最小值不得大於最大值', { timeout: 1000 })
    await expect(submit).toBeDisabled()
    await inputs.nth(0).fill('1')
    await inputs.nth(1).fill('')
    await inputs.nth(1).blur()
    await expect(page.getByRole('alert').filter({ hasText: label })).toContainText('整數', { timeout: 1000 })
    await expect(submit).toBeDisabled()
    await inputs.nth(1).fill(String(maximum))
    await inputs.nth(1).blur()
    await expect(submit).toBeEnabled()
  }
  expect(submissions).toBe(0)
})

test('all six zero ranges survive generation, saving, and browser reload', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: '資料集庫' }).click()
  await page.getByTestId('create-dataset').click()
  await page.getByRole('button', { name: '進階設定' }).click()
  for (const [label] of fields) {
    await page.getByRole('spinbutton', { name: label + '最小值', exact: true }).fill('0')
    await page.getByRole('spinbutton', { name: label + '最大值', exact: true }).fill('0')
  }
  const createdResponse = page.waitForResponse(response =>
    response.request().method() === 'POST' && response.url().endsWith('/api/datasets'))
  await page.getByRole('button', { name: '生成並保存小型資料集' }).click()
  const response = await createdResponse
  expect(response.status()).toBe(201)
  const { id } = await response.json()
  const saved = page.locator(`[data-dataset-id="${id}"]`)
  await expect(saved).toBeVisible()
  await expect(page.getByText('資料集檢視')).toBeVisible()
  await page.reload()
  await expect(saved).toBeVisible()
  await saved.getByRole('button').click()
  await expect(page.getByText('資料集檢視')).toBeVisible()
  const reloadedResponse = await page.request.get(`${response.url()}/${id}`)
  expect(reloadedResponse.ok()).toBeTruthy()
  const reloaded = await reloadedResponse.json()
  expect(reloaded.config.attributes).toEqual({
    person_interests: { minimum: 0, maximum: 0 }, person_expertise: { minimum: 0, maximum: 0 },
    course_fields: { minimum: 0, maximum: 0 }, course_methods: { minimum: 0, maximum: 0 },
    community_themes: { minimum: 0, maximum: 0 }, community_activities: { minimum: 0, maximum: 0 },
  })
  for (const entity of reloaded.entities) {
    for (const property of ['興趣', '專長', '領域', '教學型態', '主題', '活動特徵']) {
      expect(entity.properties).not.toHaveProperty(property)
    }
  }
  await page.getByRole('tab', { name: '六張二元表' }).click()
  await expect(page.locator('.table-heading h3').first()).toHaveText('人物形式脈絡')
})
