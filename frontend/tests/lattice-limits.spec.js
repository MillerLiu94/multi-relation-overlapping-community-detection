import { expect, test } from '@playwright/test'

test('large results can be searched before loading the graph', async ({ page }) => {
  const concepts = Array.from({ length: 300 }, (_, id) => ({ id, objects: [`object-${id}`], attributes: [], upper: id ? [id - 1] : [], lower: [] }))
  await page.route('**/api/datasets/*/lattices', route => route.fulfill({ json: {
    id: 'result', version: 'v1', created_at: new Date().toISOString(),
    lattices: Object.fromEntries(['people', 'courses', 'communities'].map(key => [key, { concepts }]))
  } }))
  await page.goto('/')
  await page.getByRole('button', { name: '資料集庫' }).click()
  await page.getByTestId('create-dataset').click()
  await page.getByRole('button', { name: '生成並保存小型資料集' }).click()
  await page.getByRole('tab', { name: '初始概念格' }).click()
  await expect(page.getByText('此圖有 300 個節點')).toBeVisible()
  await expect(page.getByTestId('lattice-graph')).toHaveCount(0)
  await page.getByLabel('搜尋概念').fill('object-299')
  await expect(page.getByText('符合 1 個概念')).toBeVisible()
  await page.getByText('概念 299', { exact: true }).click()
  await expect(page.getByText('物件：object-299')).toBeVisible()
  await page.getByRole('button', { name: '載入完整圖' }).click()
  await expect(page.getByTestId('lattice-graph')).toBeVisible()
})

test('a stopped job explains that no complete result was produced', async ({ page }) => {
  await page.route('**/api/datasets/*/jobs', route => route.fulfill({ json: [{
    id: 'job', status: 'stopped', stage: 'stopped', created_at: new Date().toISOString(),
    finished_at: new Date().toISOString(), reason: '計算超過 10 秒上限，未產生完整結果。'
  }] }))
  await page.goto('/')
  await page.getByRole('button', { name: '資料集庫' }).click()
  await page.getByTestId('create-dataset').click()
  await page.getByRole('button', { name: '生成並保存小型資料集' }).click()
  await page.getByRole('tab', { name: '初始概念格' }).click()
  await expect(page.getByText('工作狀態：超過計算上限而停止', { exact: false })).toBeVisible()
  await expect(page.getByText('原因：計算超過 10 秒上限，未產生完整結果。')).toBeVisible()
})

