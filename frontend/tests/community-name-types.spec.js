import { expect, test } from '@playwright/test'

for (const neutral of [false, true]) {
  test(`community names match recorded types when clicking entities (${neutral ? 'zero' : 'default'} themes)`, async ({ page }) => {
    await page.goto('/')
    await page.getByRole('button', { name: '資料集庫' }).click()
  await page.getByTestId('create-dataset').click()
    await page.getByRole('button', { name: '進階設定' }).click()
    await page.getByRole('spinbutton', { name: '社團數', exact: true }).fill('17')
    await page.getByRole('spinbutton', { name: '隨機種子', exact: true }).fill('44')
    if (neutral) {
      await page.getByRole('spinbutton', { name: '社團主題最小值', exact: true }).fill('0')
      await page.getByRole('spinbutton', { name: '社團主題最大值', exact: true }).fill('0')
    }
    const creation = page.waitForResponse(response =>
      response.request().method() === 'POST' && response.url().endsWith('/api/datasets'))
    await page.getByRole('button', { name: '生成並保存小型資料集' }).click()
    const response = await creation
    expect(response.status()).toBe(201)
    const { id } = await response.json()
    const reloaded = await page.request.get(`${response.url()}/${id}`)
    expect(reloaded.ok()).toBeTruthy()
    const communities = (await reloaded.json()).entities.filter(entity => entity.type === 'community')
    expect(new Set(communities.map(entity => entity.properties['社團類型'][0])).size).toBe(2)
    await expect(page.locator('.dataset-title p')).toContainText(id.slice(0, 8))
    await expect(page.locator('.el-overlay.is-drawer')).toBeHidden()
    await expect(page.locator('main .el-loading-mask')).toBeHidden()
    await page.getByRole('radiogroup', { name: '實體類型' })
      .getByRole('radio', { name: /^社團 \d+$/ }).locator('xpath=..').click()
    const group = page.locator('.entity-list')
    for (const entity of communities) {
      const kind = entity.properties['社團類型'][0]
      if (kind === '研究團隊') expect(entity.label).toMatch(/研究(團隊|小組|協作團隊|專題組)$/)
      else expect(entity.label).toMatch(/(社|會|社群)$/)
      if (neutral) expect(entity.label).toMatch(/^探索交流/)
      await group.getByRole('button').filter({ hasText: entity.label }).click()
      const card = page.locator('.property-card')
      await expect(card.locator('h3')).toHaveText(entity.label)
      const type = card.locator('.el-descriptions__label').filter({ hasText: /^社團類型$/ })
        .locator('xpath=following-sibling::*[1]')
      await expect(type).toHaveText(kind)
    }
  })
}
