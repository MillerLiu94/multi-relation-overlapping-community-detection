import { expect, test } from '@playwright/test'
import { emptyDatasets, openWorkspace, VALIDATION_PASSED } from './research-flow-helpers.js'

test('empty workspace shows four-step flow strip and default-value hint', async ({ page }) => {
  await emptyDatasets(page)
  await page.goto('/')
  const nav = page.getByRole('navigation', { name: '研究流程' })
  await expect(nav).toBeVisible()
  await expect(nav.getByRole('listitem')).toHaveCount(4)
  const first = nav.getByRole('button', { name: /建立資料集/ })
  await expect(first).toHaveAttribute('aria-current', 'step')
  await expect(nav.getByText('未解鎖')).toHaveCount(3)
  await expect(nav.getByRole('button')).toHaveCount(1)
  await expect(page.getByText('建立第一份合成資料集後，就能依流程檢視資料、檢查資料，並選擇推論或建立初始概念格。')).toBeVisible()
  await first.click()
  await expect(page.getByText('不確定要填什麼時，可直接使用預設值。')).toBeVisible()
  await expect(page.getByRole('button', { name: '生成並保存小型資料集' })).toBeVisible()
})

test('flow strip is hidden on load error', async ({ page }) => {
  await page.route('**/api/datasets', route => route.fulfill({ status: 500, json: { detail: 'bad' } }))
  await page.goto('/')
  await expect(page.getByRole('button', { name: '重新載入' })).toBeVisible()
  await expect(page.getByRole('navigation', { name: '研究流程' })).toHaveCount(0)
})

test('empty flow strip fits narrow viewport and opens drawer by keyboard', async ({ page }) => {
  await emptyDatasets(page)
  await page.setViewportSize({ width: 390, height: 844 })
  await page.goto('/')
  const nav = page.getByRole('navigation', { name: '研究流程' })
  await expect(nav).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
  const first = nav.getByRole('button', { name: /建立資料集/ })
  await first.focus()
  await expect(first).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(page.getByRole('button', { name: '生成並保存小型資料集' })).toBeVisible()
})

test('workspace flow strip navigates and rail groups follow the research flow', async ({ page, request }) => {
  await openWorkspace(page, request)
  const flow = page.getByRole('navigation', { name: '研究流程' })
  await expect(flow).toBeVisible()
  const view = flow.getByRole('button', { name: /^檢視資料/ })
  await expect(view).toHaveAttribute('aria-current', 'step')
  await expect(flow.getByText('已建立')).toBeVisible()
  await expect(flow.getByRole('button', { name: /建立資料集/ })).toHaveCount(0)
  await expect(flow.getByText('兩者各自獨立，可只做一項')).toBeVisible()
  const validation = flow.getByRole('button', { name: /^資料檢查/ })
  const inference = flow.getByRole('button', { name: /^推論/ })
  const lattice = flow.getByRole('button', { name: /^初始概念格/ })
  await expect(validation).toContainText('尚未檢查')
  await expect(inference).toContainText('未開始')
  await expect(lattice).toContainText('需先通過檢查')
  const rail = page.getByRole('tablist', { name: '資料集檢視區段' })
  await expect(rail.locator('.rail-group')).toHaveText(['1 檢視資料', '2 資料檢查', '3 分析', '紀錄'])
  await expect(rail.locator('.rail-status')).toHaveCount(3)
  await expect(rail.locator('.rail-status').first()).toHaveAttribute('aria-hidden', 'true')
  await expect(rail.getByRole('tab', { name: 'RDFS 推論' })).toHaveAttribute('aria-label', 'RDFS 推論')
  await validation.focus()
  await expect(validation).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(validation).toHaveAttribute('aria-current', 'step')
  await expect(page.getByRole('heading', { name: '資料檢查' })).toBeVisible()
  await view.click()
  await expect(view).toHaveAttribute('aria-current', 'step')
  await expect(page.getByRole('heading', { name: '資料實體' })).toBeVisible()
  await inference.click()
  await expect(inference).toHaveAttribute('aria-current', 'step')
  await expect(page.getByRole('region', { name: 'RDFS 推論' })).toBeVisible()
  await lattice.click()
  await expect(lattice).toHaveAttribute('aria-current', 'step')
  await expect(page.getByRole('heading', { name: '初始概念格' })).toBeVisible()
})

test('flow statuses follow validation, inference and lattice state rules', async ({ page, request }) => {
  const state = await openWorkspace(page, request)
  const flow = page.getByRole('navigation', { name: '研究流程' })
  const validation = flow.getByRole('button', { name: /^資料檢查/ })
  const inference = flow.getByRole('button', { name: /^推論/ })
  const lattice = flow.getByRole('button', { name: /^初始概念格/ })
  const verify = async (tab, expected) => {
    await page.getByRole('tab', { name: tab }).click()
    for (const [locator, text] of expected) await expect(locator).toContainText(text)
  }
  const failed = { id: 'val1', version: 'v1', passed: false, issues: [], incomplete: [] }
  state.validation = { current_version: 'v1', latest: failed, history: [{ ...failed, created_at: '2026-01-01T00:00:00Z' }] }
  await verify('資料檢查', [[validation, '未通過'], [lattice, '需先通過檢查']])
  state.validation = {
    current_version: 'v1',
    latest: { ...failed, passed: true },
    history: [{ ...failed, passed: true, created_at: '2026-01-01T00:00:00Z' }],
  }
  await verify('實體瀏覽', [[validation, '已通過'], [lattice, '可建立']])
  state.inference = [{ id: 'inf1', status: 'running' }]
  state.jobs = [{ id: 'lat1', status: 'waiting' }]
  await verify('資料檢查', [[inference, '進行中'], [lattice, '建立中']])
  state.inference = [{ id: 'inf1', status: 'completed' }]
  state.jobs = []
  state.lattices = { id: 'lat1', version: 'v1', created_at: '2026-01-01T00:00:00Z', lattices: {} }
  await verify('實體瀏覽', [[inference, '已完成'], [lattice, '已建立']])
  state.inference = [{ id: 'inf1', status: 'failed' }]
  state.lattices = { ...state.lattices, version: 'v0' }
  await verify('資料檢查', [[inference, '未完成'], [lattice, '需重建']])
})

test('single status source failure becomes unknown without blocking other steps', async ({ page, request }) => {
  const state = await openWorkspace(page, request, { validation: VALIDATION_PASSED, errors: { inference: true } })
  const flow = page.getByRole('navigation', { name: '研究流程' })
  const validation = flow.getByRole('button', { name: /^資料檢查/ })
  const inference = flow.getByRole('button', { name: /^推論/ })
  const lattice = flow.getByRole('button', { name: /^初始概念格/ })
  await expect(validation).toContainText('已通過')
  await expect(lattice).toContainText('可建立')
  await expect(inference).toContainText('狀態未知')
  await inference.click()
  await expect(inference).toHaveAttribute('aria-current', 'step')
  state.errors = { validation: true }
  await page.getByRole('tab', { name: '資料檢查' }).click()
  await expect(validation).toContainText('狀態未知')
  await expect(inference).toContainText('未開始')
  await expect(lattice).toContainText('狀態未知')
  state.validation = { current_version: 'v1', latest: null, history: [] }
  state.errors = { jobs: true }
  await page.getByRole('tab', { name: '實體瀏覽' }).click()
  await expect(validation).toContainText('尚未檢查')
  await expect(inference).toContainText('未開始')
  await expect(lattice).toContainText('狀態未知')
})

test('workspace flow strip and grouped rail fit mobile viewport', async ({ page, request }) => {
  await page.setViewportSize({ width: 390, height: 844 })
  await openWorkspace(page, request)
  const flow = page.getByRole('navigation', { name: '研究流程' })
  await expect(flow).toBeVisible()
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true)
  await expect(page.getByRole('tab', { name: '資料檢查' })).toBeVisible()
  await expect(page.locator('.rail-group').first()).toBeVisible()
})

test('every section shows a purpose description', async ({ page, request }) => {
  await openWorkspace(page, request)
  const rail = page.getByRole('tablist', { name: '資料集檢視區段' })
  const purposes = [
    ['實體瀏覽', '檢視人物、課程與社團三類實體'],
    ['六張二元表', '以六張二元表查看三張形式脈絡與三張關係脈絡'],
    ['人物間關係', '列出人物之間的共同修課、共同社團、好友與血緣關係'],
    ['多重關係分析', '依目前資料版本與關係權重'],
    ['互動關係圖', '以圖形檢視人物、課程與社團節點'],
    ['資料檢查', '檢查目前資料版本的內容與六張二元表'],
    ['RDFS 推論', '產生新增事實與推論閉包'],
    ['初始概念格', '依目前資料版本的三張形式脈絡'],
    ['版本歷史', '查看資料集的版本、檢查紀錄與各項計算結果的歷史'],
  ]
  for (const [tab, text] of purposes) {
    await rail.getByRole('tab', { name: tab }).click()
    await expect(page.getByText(text).first()).toBeVisible()
  }
})

test('validation pass unlocks concept lattice without chaining inference to lattice', async ({ page, request }) => {
  const state = await openWorkspace(page, request, { validation: VALIDATION_PASSED })
  const flow = page.getByRole('navigation', { name: '研究流程' })
  const validation = flow.getByRole('button', { name: /^資料檢查/ })
  await validation.click()
  await expect(page.getByText('已通過，可建立初始概念格')).toBeVisible()
  await page.getByRole('button', { name: '前往初始概念格' }).click()
  await expect(flow.getByRole('button', { name: /^初始概念格/ })).toHaveAttribute('aria-current', 'step')
  await expect(page.getByRole('heading', { name: '初始概念格' })).toBeVisible()
  state.validation = {
    current_version: 'v2',
    latest: { ...VALIDATION_PASSED.latest, id: 'val2', version: 'v2', passed: false },
    history: [
      VALIDATION_PASSED.history[0],
      { ...VALIDATION_PASSED.latest, id: 'val2', version: 'v2', passed: false, created_at: '2026-01-02T00:00:00Z' },
    ],
  }
  await page.getByRole('tab', { name: '資料檢查' }).click()
  await page.locator('.history-select .el-select__wrapper').click()
  await page.getByRole('option', { name: /· 通過$/ }).click()
  await expect(page.getByText('已通過，可建立初始概念格')).toHaveCount(0)
})

test('inference completion does not prompt concept lattice', async ({ page, request }) => {
  await openWorkspace(page, request, {
    validation: VALIDATION_PASSED,
    inference: [{ id: 'inf1', status: 'completed' }],
  })
  const flow = page.getByRole('navigation', { name: '研究流程' })
  await expect(flow.getByRole('button', { name: /^推論/ })).toContainText('已完成')
  await expect(page.getByRole('button', { name: '前往初始概念格' })).toHaveCount(0)
  await flow.getByRole('button', { name: /^推論/ }).click()
  await expect(flow.getByRole('button', { name: /^推論/ })).toHaveAttribute('aria-current', 'step')
  await expect(page.getByText('前往初始概念格')).toHaveCount(0)
  await expect(page.getByText('本次流程完成')).toHaveCount(0)
})
