import { expect, test } from '@playwright/test'
import { VALIDATION_PASSED } from './research-flow-helpers.js'

const API = process.env.E2E_API_URL || 'http://127.0.0.1:8000'
const reply = (route, body) => route.fulfill({ status: 200, json: body })

async function openFlowWorkspace(page, request, initial = {}) {
  const response = await request.post(`${API}/api/datasets`, { data: {} })
  const { id } = await response.json()
  const state = {
    validation: { current_version: 'v1', latest: null, history: [] },
    inference: [], lattices: null, jobs: [], errors: {}, ...initial,
  }
  await page.route('**/api/datasets/*/validations', route => {
    if (route.request().method() !== 'GET') return route.continue()
    return state.errors.validation ? route.fulfill({ status: 500, json: { detail: 'x' } }) : reply(route, state.validation)
  })
  await page.route('**/api/datasets/*/inference-jobs', route => {
    if (route.request().method() !== 'GET') return route.continue()
    return state.errors.inference ? route.fulfill({ status: 500, json: { detail: 'x' } }) : reply(route, state.inference)
  })
  await page.route('**/api/datasets/*/lattices', route => reply(route, state.lattices))
  await page.route('**/api/datasets/*/jobs', route =>
    state.errors.jobs ? route.fulfill({ status: 500, json: { detail: 'x' } }) : reply(route, state.jobs))
  await page.goto('/')
  await page.getByRole('button', { name: '資料集庫' }).click()
  await page.locator(`[role="option"][data-dataset-id="${id}"]`).click()
  return state
}

function emptyLattices() {
  return {
    people: { concepts: [] },
    courses: { concepts: [] },
    communities: { concepts: [] },
  }
}

function trackRequests(page) {
  const counts = {}
  page.on('request', request => {
    if (request.method() !== 'GET') return
    const path = new URL(request.url()).pathname
    if (!path.startsWith('/api/datasets/')) return
    counts[path] = (counts[path] || 0) + 1
  })
  return counts
}

function resetCounts(counts) {
  for (const key of Object.keys(counts)) delete counts[key]
}

function resourceCount(counts, resource) {
  return Object.entries(counts)
    .filter(([path]) => path.endsWith(`/${resource}`))
    .reduce((total, [, count]) => total + count, 0)
}

test('flow panels reuse one shared request per resource and idle lattice does not poll', async ({ page, request }) => {
  const counts = trackRequests(page)
  await openFlowWorkspace(page, request, {
    validation: VALIDATION_PASSED,
    inference: [{ id: 'inf1', status: 'completed' }],
    lattices: { id: 'lat1', version: 'v1', created_at: '2026-01-01T00:00:00Z', lattices: emptyLattices() },
  })
  const flow = page.getByRole('navigation', { name: '研究流程' })
  await expect(flow.getByRole('button', { name: /^推論/ })).toContainText('已完成')

  resetCounts(counts)
  await page.getByRole('tab', { name: '資料檢查' }).click()
  await expect(page.getByRole('heading', { name: '資料檢查' })).toBeVisible()
  await expect.poll(() => resourceCount(counts, 'validations')).toBe(1)
  await page.waitForTimeout(250)
  expect(resourceCount(counts, 'validations')).toBe(1)
  expect(resourceCount(counts, 'inference-jobs')).toBe(1)
  expect(resourceCount(counts, 'lattices')).toBe(1)
  expect(resourceCount(counts, 'jobs')).toBe(1)

  resetCounts(counts)
  await page.getByRole('tab', { name: 'RDFS 推論' }).click()
  await expect(page.getByRole('region', { name: 'RDFS 推論' })).toBeVisible()
  await expect.poll(() => resourceCount(counts, 'inference-jobs')).toBe(1)
  await page.waitForTimeout(250)
  expect(resourceCount(counts, 'inference-jobs')).toBe(1)
  expect(resourceCount(counts, 'validations')).toBe(1)
  expect(resourceCount(counts, 'lattices')).toBe(1)
  expect(resourceCount(counts, 'jobs')).toBe(1)

  resetCounts(counts)
  await page.getByRole('tab', { name: '初始概念格' }).click()
  await expect(page.getByRole('heading', { name: '初始概念格' })).toBeVisible()
  await expect.poll(() => resourceCount(counts, 'lattices')).toBe(1)
  await page.waitForTimeout(1200)
  expect(resourceCount(counts, 'lattices')).toBe(1)
  expect(resourceCount(counts, 'validations')).toBe(1)
  expect(resourceCount(counts, 'jobs')).toBe(1)
  expect(resourceCount(counts, 'inference-jobs')).toBe(1)
})

test('active inference job polls only its list and stops when completed', async ({ page, request }) => {
  const counts = trackRequests(page)
  const state = await openFlowWorkspace(page, request, {
    validation: VALIDATION_PASSED,
    inference: [{ id: 'inf2', status: 'running', created_at: '2026-01-01T00:00:00Z' }],
  })
  const flow = page.getByRole('navigation', { name: '研究流程' })
  await expect(flow.getByRole('button', { name: /^推論/ })).toContainText('進行中')

  resetCounts(counts)
  await expect.poll(() => resourceCount(counts, 'inference-jobs'), { timeout: 4000 }).toBeGreaterThanOrEqual(2)
  expect(resourceCount(counts, 'validations')).toBe(0)
  expect(resourceCount(counts, 'lattices')).toBe(0)
  expect(resourceCount(counts, 'jobs')).toBe(0)

  state.inference = [{ id: 'inf2', status: 'completed', created_at: '2026-01-01T00:00:00Z' }]
  await expect(flow.getByRole('button', { name: /^推論/ })).toContainText('已完成', { timeout: 4000 })
  const settled = resourceCount(counts, 'inference-jobs')
  await page.waitForTimeout(1500)
  expect(resourceCount(counts, 'inference-jobs')).toBe(settled)
  expect(resourceCount(counts, 'validations')).toBe(0)
})

test('active lattice job polls jobs then refetches lattice and validation once completed', async ({ page, request }) => {
  const counts = trackRequests(page)
  const state = await openFlowWorkspace(page, request, {
    validation: VALIDATION_PASSED,
    jobs: [{ id: 'lat2', status: 'running', stage: 'people', created_at: '2026-01-01T00:00:00Z' }],
  })
  const flow = page.getByRole('navigation', { name: '研究流程' })
  await expect(flow.getByRole('button', { name: /^初始概念格/ })).toContainText('建立中')

  resetCounts(counts)
  await expect.poll(() => resourceCount(counts, 'jobs'), { timeout: 4000 }).toBeGreaterThanOrEqual(2)
  expect(resourceCount(counts, 'validations')).toBe(0)
  expect(resourceCount(counts, 'lattices')).toBe(0)
  expect(resourceCount(counts, 'inference-jobs')).toBe(0)

  state.jobs = [{ id: 'lat2', status: 'completed', stage: 'completed', created_at: '2026-01-01T00:00:00Z' }]
  state.lattices = { id: 'lat2', version: 'v1', created_at: '2026-01-01T00:00:00Z', lattices: emptyLattices() }
  await expect(flow.getByRole('button', { name: /^初始概念格/ })).toContainText('已建立', { timeout: 4000 })
  await expect.poll(() => resourceCount(counts, 'lattices')).toBe(1)
  expect(resourceCount(counts, 'validations')).toBe(1)
  const settled = resourceCount(counts, 'jobs')
  await page.waitForTimeout(1500)
  expect(resourceCount(counts, 'jobs')).toBe(settled)
})
