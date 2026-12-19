import { expect, test } from '@playwright/test'

test('graph filters seven relation kinds and explains missing legacy relations', async ({ page }) => {
  const id = 'legacy-graph'
  const entities = [
    ['a', 'Alice', 'person'], ['b', 'Bob', 'person'], ['teacher', 'Teacher', 'person'],
    ['course', 'Course', 'course'], ['club', 'Club', 'community'],
  ].map(([key, label, type]) => ({ id: key, label, type, properties: {} }))
  const nodes = entities.map(({ id: nodeId, label, type }) => ({ id: nodeId, label, group: type }))
  const directed = (category, from, to, label) => ({
    id: `${category}:${from}:${to}`, category, from, to, label, arrows: 'to',
  })
  const symmetric = (category, label) => ({ id: `${category}:a:b`, category, from: 'a', to: 'b', label })
  const graph = {
    nodes,
    edges: [directed('enrollment', 'a', 'course', '選課'),
      directed('teaching', 'teacher', 'course', '授課'),
      directed('membership', 'a', 'club', '社團成員'),
      symmetric('shared-course', '共同修課'), symmetric('shared-community', '共同社團')],
    generation_status: { friends: 'not_generated', blood: 'not_generated' },
  }
  const metadata = { id, created_at: '2000-01-01T00:00:00Z', generator_version: '1.1.1',
    config: { students: 2, teachers: 1 }, entities }
  await page.route('**/api/datasets**', async route => {
    const path = new URL(route.request().url()).pathname
    if (path === '/api/datasets') return route.fulfill({ json: [metadata] })
    if (path.endsWith(`/${id}/tables`)) return route.fulfill({ json: {} })
    if (path.endsWith(`/${id}/graph`)) return route.fulfill({ json: graph })
    if (path.endsWith(`/${id}`)) return route.fulfill({ json: metadata })
    return route.fulfill({ status: 404, json: { detail: 'not found' } })
  })

  await page.goto('/')
  await page.getByRole('button', { name: '資料集庫' }).click()
  await page.getByRole('option', { name: /2 學生 · 1 教師/ }).click()
  await page.getByRole('tab', { name: '互動關係圖' }).click()
  const canvas = page.getByTestId('relationship-graph')
  const filters = page.getByRole('group', { name: '顯示關係' })
  await expect(filters.getByRole('checkbox')).toHaveCount(7)
  await expect(canvas).toHaveAttribute('data-edges', '5')
  await expect(page.getByRole('status')).toContainText('好友尚未生成；血緣尚未生成')
  await filters.getByText('共同修課', { exact: true }).click()
  await expect(canvas).toHaveAttribute('data-edges', '4')
  await page.getByRole('button', { name: '全部顯示' }).click()
  await expect(canvas).toHaveAttribute('data-edges', '5')
  const labels = page.getByRole('checkbox', { name: '顯示所有連線文字' })
  await expect(labels).not.toBeChecked()
  await expect(canvas).toHaveAttribute('data-edge-labels', 'off')
  await page.evaluate(() => {
    window.__readyHistory = []
    const graph = document.querySelector('[data-testid="relationship-graph"]')
    new MutationObserver(() => window.__readyHistory.push(graph.dataset.ready))
      .observe(graph, { attributes: true, attributeFilter: ['data-ready'] })
  })
  await page.getByText('顯示所有連線文字', { exact: true }).click()
  await expect(labels).toBeChecked()
  await expect(canvas).toHaveAttribute('data-edge-labels', 'on')
  await expect(canvas).toHaveAttribute('data-ready', 'true')
  await expect(canvas).toHaveAttribute('data-edges', '5')
  expect(await page.evaluate(() => window.__readyHistory)).not.toContain('false')
  await page.getByText('顯示所有連線文字', { exact: true }).click()
  await expect(labels).not.toBeChecked()
  await expect(canvas).toHaveAttribute('data-edge-labels', 'off')
  await expect(canvas).toHaveAttribute('data-ready', 'true')
  expect(await page.evaluate(() => window.__readyHistory)).not.toContain('false')
})
