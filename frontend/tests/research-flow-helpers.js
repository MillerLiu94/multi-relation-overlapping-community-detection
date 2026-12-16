import { openDataset } from './dataset-helpers.js'

export const emptyDatasets = page => page.route('**/api/datasets', route =>
  route.request().method() === 'GET' ? route.fulfill({ json: [] }) : route.continue())

export const VALIDATION_PASSED = {
  current_version: 'v1',
  latest: { id: 'val1', version: 'v1', passed: true, issues: [], incomplete: [] },
  history: [{ id: 'val1', version: 'v1', created_at: '2026-01-01T00:00:00Z', passed: true, issues: [], incomplete: [] }],
}

const reply = (route, body) => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(body) })

export async function openWorkspace(page, request, initial = {}) {
  const response = await request.post('http://127.0.0.1:8000/api/datasets', { data: {} })
  const { id } = await response.json()
  const state = {
    validation: { current_version: 'v1', latest: null, history: [] },
    inference: [],
    lattices: null,
    jobs: [],
    errors: {},
    ...initial,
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
  await openDataset(page, id)
  return state
}
