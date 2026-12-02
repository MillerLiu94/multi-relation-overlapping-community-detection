import { expect, test } from '@playwright/test'

test('records browser graph rendering time for 2,300 entities', async ({ page, request }) => {
  const response = await request.post('http://127.0.0.1:8000/api/datasets', {
    data: {
      students: 1600, teachers: 400, overlapping_people: 100,
      courses: 300, communities: 100, seed: 42,
    },
  })
  expect(response.ok()).toBeTruthy()

  await page.goto('/')
  await expect(page.getByText('資料集檢視')).toBeVisible()
  await page.getByRole('tab', { name: '關係分析', exact: true }).click()
  const graphTab = page.getByRole('tab', { name: '互動關係圖' })
  const started = Date.now()
  await graphTab.click()
  const graph = page.getByTestId('relationship-graph')
  await expect(graph).toHaveAttribute('data-ready', 'true', { timeout: 120_000 })

  expect(await graph.getAttribute('data-nodes')).toBe('2300')
  console.log(`2,300-node browser graph stabilized in ${Date.now() - started} ms`)
})
