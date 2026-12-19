import { expect, test } from '@playwright/test'

test('concept list loads more while scrolling and remains searchable', async ({ page }) => {
  const concepts = Array.from({ length: 75 }, (_, id) => ({
    id, objects: [`object-${id}`], attributes: [], upper: [], lower: []
  }))
  await page.route('**/api/datasets/*/lattices', route => route.fulfill({ json: {
    id: 'scroll', version: 'v1', created_at: new Date().toISOString(),
    lattices: Object.fromEntries(['people', 'courses', 'communities'].map(key => [key, { concepts }]))
  } }))
  await page.goto('/')
  await page.getByRole('button', { name: '資料集庫' }).click()
  await page.getByTestId('create-dataset').click()
  await page.getByRole('button', { name: '生成並保存小型資料集' }).click()
  await page.getByRole('tab', { name: '初始概念格' }).click()
  const list = page.getByRole('region', { name: '概念清單' })
  await expect(list.getByText('概念 49', { exact: true })).toBeAttached()
  await expect(list.getByText('概念 74', { exact: true })).toHaveCount(0)
  await list.evaluate(element => { element.scrollTop = element.scrollHeight })
  await expect(list.getByText('概念 74', { exact: true })).toBeAttached()
  await page.getByLabel('搜尋概念').fill('object-74')
  await expect(list.getByText('概念 74', { exact: true })).toBeVisible()
})

test('three lattices support graph selection, navigation and list linking', async ({ page }) => {
  const lattices = Object.fromEntries(['people', 'courses', 'communities'].map((key, i) => [key, {
    concepts: [{ id: i, objects: [`${key}-object`], attributes: [`${key}-attribute`], upper: [], lower: [] }]
  }]))
  await page.route('**/api/datasets/*/lattices', route => route.fulfill({ json: {
    id: 'exploration', version: 'v1', created_at: new Date().toISOString(), lattices
  } }))
  await page.goto('/')
  await page.getByRole('button', { name: '資料集庫' }).click()
  await page.getByTestId('create-dataset').click()
  await page.getByRole('button', { name: '生成並保存小型資料集' }).click()
  await page.getByRole('tab', { name: '初始概念格' }).click()
  await expect(page.getByRole('heading', { name: '初始概念格' })).toBeVisible()
  const chart = page.getByTestId('lattice-graph')
  await expect(page.getByText('圖中 1 個概念')).toBeVisible()
  await expect.poll(async () => (await chart.boundingBox())?.height ?? 0).toBeGreaterThan(300)
  const initialHeight = (await chart.boundingBox()).height
  await page.getByRole('button', { name: '展開圖表' }).click()
  await expect(page.getByRole('button', { name: '收合圖表' })).toBeVisible()
  await expect.poll(async () => (await chart.boundingBox())?.height ?? 0).toBeGreaterThan(initialHeight + 100)
  await page.getByRole('button', { name: '收合圖表' }).click()
  await expect(page.getByRole('button', { name: '展開圖表' })).toBeVisible()
  for (const [index, name] of ['人物', '課程', '社團'].entries()) {
    await page.getByRole('tab', { name, exact: true }).last().click()
    const graph = page.getByTestId('lattice-graph')
    await expect(graph).toBeVisible()
    await page.getByRole('button', { name: '回到完整視野' }).click()
    await page.waitForTimeout(600)
    await graph.scrollIntoViewIfNeeded()
    await page.waitForTimeout(300)
    const box = await graph.boundingBox()
    await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2)
    const details = page.getByRole('region', { name: '選取的概念' })
    await expect(details).toContainText(`概念 ${index}`, { timeout: 4000 })
    await expect(details).toContainText(`${['people', 'courses', 'communities'][index]}-attribute`)
    await page.mouse.move(box.x + 30, box.y + 30)
    await page.mouse.wheel(0, -200)
    await page.mouse.down(); await page.mouse.move(box.x + 80, box.y + 70); await page.mouse.up()
    await page.getByRole('button', { name: '回到完整視野' }).click()
    await page.getByLabel('搜尋概念').fill(`${['people', 'courses', 'communities'][index]}-object`)
    await page.getByText(`概念 ${index}`, { exact: true }).last().click()
    await page.getByRole('button', { name: '在圖中定位' }).click()
    await expect(details).toContainText(`${['people', 'courses', 'communities'][index]}-object`)
    await page.getByLabel('搜尋概念').clear()
  }
})

test('direct neighbours are arranged from general to specific', async ({ page }) => {
  const concepts = [
    { id: 0, objects: ['a', 'b'], attributes: [], upper: [], lower: [1] },
    { id: 1, objects: ['a'], attributes: ['x'], upper: [0], lower: [] },
  ]
  await page.route('**/api/datasets/*/lattices', route => route.fulfill({ json: {
    id: 'hierarchy', version: 'v1', created_at: new Date().toISOString(),
    lattices: Object.fromEntries(['people', 'courses', 'communities'].map(key => [key, { concepts }]))
  } }))
  await page.goto('/')
  await page.getByRole('button', { name: '資料集庫' }).click()
  await page.getByTestId('create-dataset').click()
  await page.getByRole('button', { name: '生成並保存小型資料集' }).click()
  await page.getByRole('tab', { name: '初始概念格' }).click()
  await expect(page.getByRole('heading', { name: '初始概念格' })).toBeVisible()
  const graph = page.getByTestId('lattice-graph')
  await graph.scrollIntoViewIfNeeded()
  await page.getByRole('button', { name: '回到完整視野' }).click()
  await page.waitForTimeout(800)
  await graph.scrollIntoViewIfNeeded()
  const box = await graph.boundingBox()
  await page.mouse.click(box.x + box.width * 0.486, box.y + box.height * 0.3)
  await expect(page.getByRole('region', { name: '選取的概念' })).toContainText('概念 0')
  await page.mouse.click(box.x + box.width * 0.486, box.y + box.height * 0.675)
  await expect(page.getByRole('region', { name: '選取的概念' })).toContainText('概念 1')
  await page.getByText('概念 1', { exact: true }).last().click()
  await expect(page.getByText('直接上方：0；直接下方：無')).toBeVisible()
  const before = await graph.screenshot()
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2)
  await page.mouse.wheel(0, -300)
  await page.waitForTimeout(400)
  const zoomed = await graph.screenshot()
  expect(zoomed.equals(before)).toBe(false)
  const currentBox = await graph.boundingBox()
  await page.mouse.move(currentBox.x + 150, currentBox.y + 200)
  await page.mouse.down(); await page.mouse.move(currentBox.x + 200, currentBox.y + 240, { steps: 5 }); await page.mouse.up()
  await page.waitForTimeout(300)
  const panned = await graph.screenshot()
  expect(panned.equals(zoomed)).toBe(false)
  await page.getByRole('button', { name: '回到完整視野' }).click()
  await page.waitForTimeout(600)
  expect((await graph.screenshot()).equals(panned)).toBe(false)
})
