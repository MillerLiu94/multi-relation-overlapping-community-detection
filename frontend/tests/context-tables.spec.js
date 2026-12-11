import { expect, test } from '@playwright/test'

test('six tables support search, identity and relation direction', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('button', { name: '資料集庫' }).click()
  await page.getByTestId('create-dataset').click()
  await page.getByRole('button', { name: '生成並保存小型資料集' }).click()
  await page.getByRole('tab', { name: '六張二元表' }).click()
  const names = ['人物形式脈絡', '課程形式脈絡', '社團形式脈絡', '選修關係', '教授關係', '社團參與關係']
  for (const name of names) {
    await page.getByRole('tab', { name, exact: true }).click()
    const panel = page.locator('.table-panel:visible')
    await expect(panel.locator('h3')).toHaveText(name)
    await panel.getByLabel('搜尋列').fill('no-such-entity')
    await expect(panel.locator('.el-table__body tbody tr')).toHaveCount(0)
    await panel.getByLabel('搜尋列').fill('')
    await expect(panel.getByLabel('搜尋欄')).toBeVisible()
  }
  for (const name of names.slice(3)) {
    await page.getByRole('tab', { name, exact: true }).click()
    const panel = page.locator('.table-panel:visible')
    await expect(panel.locator('.matrix-axes')).toContainText('列：人物')
    const matrix = () => panel.locator('.el-table__body tbody tr').evaluateAll(rows =>
      rows.map(row => Array.from(row.querySelectorAll('td')).slice(1).map(cell => cell.innerText.trim())))
    const forward = await matrix()
    await panel.locator('details summary').first().click()
    await expect(panel.locator('details[open]').first()).toContainText('https://')
    await panel.getByRole('button', { name: '切換方向' }).click()
    const reverse = await matrix()
    expect(reverse).toEqual(forward[0].map((_, column) => forward.map(row => row[column])))
  }
})
