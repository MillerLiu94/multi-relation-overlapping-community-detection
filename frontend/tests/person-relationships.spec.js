import { expect, test } from '@playwright/test'

test('person relationships show evidence and refresh from the current dataset', async ({ page }) => {
  let requests = 0
  await page.route('**/api/datasets/*/person-relationships**', async route => {
    requests++
    await route.fulfill({ json: {
      dataset_id: 'example-dataset',
      rule_version: 'shared-participation-v1', recorded_rule_version: 'unknown',
      data_version: 'b'.repeat(64), current_data_version: 'b'.repeat(64),
      available_data_versions: ['b'.repeat(64)],
      available_rule_versions: [
        { id: 'shared-course-v1', label: '共同修課 v1（歷史）' },
        { id: 'shared-participation-v1', label: '完整人物關係 v1（最新）' },
      ],
      generation_status: requests === 1 ? { friends: 'not_generated', blood: 'not_generated' } : { friends: 'unknown', blood: 'unknown' },
      relationships: requests === 1 ? [{
        people: [{ id: 'https://example.org/alice', label: 'Alice' }, { id: 'https://example.org/bob', label: 'Bob' }],
        type: { id: 'https://example.org/sharedCourse', label: '共同修課' },
        category: { id: 'https://example.org/sharedParticipation', label: '共同參與關係' },
        evidence: [{ id: 'https://example.org/course-a', label: '課程 A' }, { id: 'https://example.org/course-b', label: '課程 B' }],
      }, {
        people: [{ id: 'https://example.org/alice', label: 'Alice' }, { id: 'https://example.org/carol', label: 'Carol' }],
        type: { id: 'https://example.org/biologicalParentOf', label: '生物學父母' },
        category: { id: 'https://example.org/bloodRelatedTo', label: '血緣' },
        supercategory: { id: 'https://example.org/biologicalKinshipWith', label: '生物學親屬關係' },
        direction: 'directed', inferred_blood: [{}, {}], evidence: [],
      }] : [],
    } })
  })
  await page.goto('/')
  await page.getByRole('button', { name: '建立資料集' }).click()
  const created = page.waitForResponse(response => response.url().endsWith('/api/datasets') && response.request().method() === 'POST')
  await page.getByRole('button', { name: '生成並保存小型資料集' }).click()
  const dataset = await (await created).json()
  await expect(page.getByText(`資料集 ${dataset.id.slice(0, 8)}`)).toBeVisible()
  await page.getByRole('tab', { name: '關係分析', exact: true }).click()
  await page.getByRole('tab', { name: '人物間關係' }).click()
  const panel = page.getByRole('region', { name: '人物間關係' })
  await expect(panel.getByRole('heading', { name: 'Alice ↔ Bob' })).toBeVisible()
  await expect(panel).toContainText('共同修課 · 共同參與關係')
  await expect(panel.getByRole('heading', { name: 'Alice → Carol' })).toBeVisible()
  await expect(panel).toContainText('生物學父母 · 血緣 · 生物學親屬關係')
  await expect(panel).toContainText('同一事實亦推導雙向血緣')
  await expect(panel).toContainText('shared-participation-v1')
  await expect(panel).toContainText('資料記錄的原規則版本：未知')
  await expect(panel).toContainText('好友尚未生成；血緣尚未生成')
  await expect(panel).toContainText('課程 A')
  await expect(panel).toContainText('課程 B')
  await panel.locator('.relationship-item').filter({ hasText: 'Alice ↔ Bob' }).getByText('人物 URI').click()
  await expect(panel).toContainText('https://example.org/alice')
  await panel.getByRole('button', { name: '重新計算' }).click()
  await expect(panel).toContainText('沒有可顯示的人物間關係')
  await expect(panel).toContainText('好友生成狀態未知；血緣生成狀態未知')
  await expect(panel.getByText('課程 A')).toHaveCount(0)
  expect(requests).toBe(2)
})

test('researchers can recalculate with a retained rule and data version', async ({ page }) => {
  test.setTimeout(30000)
  page.setDefaultTimeout(5000)
  const currentData = 'b'.repeat(64), oldData = 'a'.repeat(64)
  const course = {
    people: [{ id: 'https://example.org/alice', label: 'Alice' }, { id: 'https://example.org/bob', label: 'Bob' }],
    type: { id: 'course', label: '共同修課' }, category: { id: 'participation', label: '共同參與關係' },
    evidence: [{ id: 'https://example.org/course', label: '課程 A' }],
  }
  const community = { ...course, type: { id: 'community', label: '共同社團' },
    evidence: [{ id: 'https://example.org/club', label: '社團 A' }] }
  const selections = []
  await page.route('**/api/datasets/*/person-relationships**', async route => {
    const url = new URL(route.request().url())
    const rule = url.searchParams.get('rule_version') || 'shared-participation-v1'
    const data = url.searchParams.get('data_version') || currentData
    selections.push({ rule, data })
    const relationships = [course]
    if (rule !== 'shared-course-v1' && data === oldData) relationships.push(community)
    await route.fulfill({ json: {
      dataset_id: 'versioned-dataset', rule_version: rule, recorded_rule_version: 'unknown',
      data_version: data, current_data_version: currentData,
      available_data_versions: [currentData, oldData],
      available_rule_versions: [
        { id: 'shared-course-v1', label: '共同修課 v1（歷史）' },
        { id: 'shared-participation-v1', label: '完整人物關係 v1（最新）' },
      ], generation_status: { friends: 'unknown', blood: 'unknown' }, relationships,
    } })
  })
  await page.goto('/')
  await page.getByRole('button', { name: '建立資料集' }).click()
  const created = page.waitForResponse(response => response.url().endsWith('/api/datasets') && response.request().method() === 'POST')
  await page.getByRole('button', { name: '生成並保存小型資料集' }).click()
  const dataset = await (await created).json()
  await page.getByRole('tab', { name: '關係分析', exact: true }).click()
  await page.getByRole('tab', { name: '人物間關係' }).click()
  const panel = page.getByRole('region', { name: '人物間關係' })
  await expect(panel).toContainText('使用資料版本：')
  await panel.locator('.relationship-controls .el-select').nth(1)
    .locator('.el-select__wrapper').click()
  const oldVersionOption = page.locator('.el-select-dropdown__item')
    .filter({ hasText: `${oldData.slice(0, 12)}（歷史）` })
  await expect(oldVersionOption).toBeVisible({ timeout: 3000 })
  await oldVersionOption.click()
  await expect(panel.getByRole('heading', { name: 'Alice ↔ Bob' })).toHaveCount(2)
  await expect(panel).toContainText('社團 A')
  await panel.locator('.relationship-controls .el-select').first()
    .locator('.el-select__wrapper').click()
  const oldRuleOption = page.locator('.el-select-dropdown__item')
    .filter({ hasText: '共同修課 v1（歷史）' })
  await expect(oldRuleOption).toBeVisible()
  await oldRuleOption.click()
  await expect(panel.getByRole('heading', { name: 'Alice ↔ Bob' })).toHaveCount(1)
  await expect(panel).not.toContainText('社團 A')
  expect(selections).toContainEqual({ rule: 'shared-participation-v1', data: oldData })
  expect(selections).toContainEqual({ rule: 'shared-course-v1', data: oldData })
  expect(dataset.id).toBeTruthy()
})
