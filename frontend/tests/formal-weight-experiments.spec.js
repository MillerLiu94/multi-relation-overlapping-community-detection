import { expect, test } from '@playwright/test'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'

test('researcher saves, reopens, and downloads stage weight experiments', async ({ page, request }) => {
  const id = 'formalWeightAcceptance'
  const directory = process.env.E2E_DATASET_DIR
  await mkdir(directory, { recursive: true })
  const ttl = path.join(directory, id + '.ttl')
  await writeFile(ttl, `
    @prefix ex: <https://example.org/national-science/> .
    @prefix foaf: <http://xmlns.com/foaf/0.1/> .
    @prefix aiiso: <http://purl.org/vocab/aiiso/schema#> .
    @prefix rel: <http://purl.org/vocab/relationship/> .
    ex:A a ex:Student, foaf:Person ; ex:enrolledIn ex:Course ;
      ex:sharedCourseWith ex:B ; rel:friendOf ex:B ; ex:bloodRelatedTo ex:B .
    ex:B a ex:Student, foaf:Person ; ex:enrolledIn ex:Course .
    ex:Course a aiiso:Course .
  `)
  await writeFile(path.join(directory, id + '.json'), JSON.stringify({
    id, created_at: '2000-01-01T00:00:00Z', config: { students: 2, teachers: 1 },
  }))
  const api = process.env.E2E_API_BASE || 'http://127.0.0.1:8000'
  const base = `${api}/api/datasets/${id}`
  const history = await (await request.get(`${base}/history`)).json()
  const submitted = await request.post(`${base}/inference-jobs`, { data: {
    data_version: history.current_version, schema_id: 'university-rdfs', schema_version: '1',
    mode: 'rdfs-with-custom-rules',
  } })
  expect(submitted.status(), await submitted.text()).toBe(202)
  const { id: job } = await submitted.json()
  await expect.poll(async () =>
    (await (await request.get(`${base}/inference-jobs/${job}`)).json()).status).toBe('completed')

  await page.route('**/api/**', async route => {
    const headers = route.request().headers()
    const origin = headers.origin
    if (route.request().method() === 'OPTIONS') {
      return route.fulfill({ status: 204, headers: {
        'access-control-allow-origin': origin,
        'access-control-allow-methods': headers['access-control-request-method'],
        'access-control-allow-headers': headers['access-control-request-headers'] || '*',
      } })
    }
    const original = new URL(route.request().url())
    const response = await route.fetch({ url: `${api}${original.pathname}${original.search}` })
    await route.fulfill({ response, headers: {
      ...response.headers(), 'access-control-allow-origin': origin,
    } })
  })
  await page.goto('/')
  await page.locator(`[data-dataset-id="${id}"]`).getByRole('button').click()
  await page.getByRole('tab', { name: 'RDFS 推論' }).click()
  await page.getByRole('button', { name: '查看正式權重' }).click()
  const single = page.getByRole('region', { name: '單一推理階段的正式權重' })
  await expect(single.getByRole('button', { name: '儲存目前結果' })).toBeEnabled()
  await single.getByRole('button', { name: '儲存目前結果' }).click()
  await expect(single.getByText(/資料版本/)).toBeVisible()

  await page.getByRole('button', { name: '並排比較正式權重' }).click()
  const comparison = page.getByRole('region', { name: '並排比較推理階段權重' })
  await expect(comparison.getByText('全資料集有效配對變動')).toBeVisible()
  const historyPanel = comparison.getByRole('region', { name: '已保存正式權重實驗' })
  await historyPanel.getByRole('button', { name: '儲存目前結果' }).click()
  const recordsPath = `${base}/inference-jobs/${job}/formal-weight-experiments`
  await expect.poll(async () => (await request.get(recordsPath)).json()).toHaveLength(2)
  const records = await (await request.get(recordsPath)).json()
  expect(records).toHaveLength(2)
  const singleRecord = await (await request.get(`${recordsPath}/${records[1].id}`)).json()
  expect(singleRecord.result.stage).toBe('S0')

  await writeFile(ttl, (await readFile(ttl, 'utf8')) + '\n# changed after experiment\n')
  await request.get(`${base}/history`)
  await request.post(`${api}/api/relationship-weights`, { data: {
    weights: { R1: 9, R2: 8, R3: 7, R4: 6 },
  } })
  await historyPanel.getByRole('button', { name: /^開啟 S0 ·/ }).click()
  await expect(historyPanel.getByText('保存階段 S0', { exact: false })).toBeVisible()
  await expect(historyPanel.getByText(singleRecord.config.data_version, { exact: true })).toBeVisible()
  await historyPanel.getByText('查看保存的實際輸出 JSON').click()
  await expect(historyPanel.locator('pre')).toContainText('supporting_facts')

  const downloadReady = page.waitForEvent('download')
  await historyPanel.getByRole('button', { name: '下載此實驗 JSON' }).click()
  const download = await downloadReady
  expect(download.suggestedFilename()).toBe(`formal-weight-experiment-${singleRecord.id}.json`)
  expect(JSON.parse(await readFile(await download.path(), 'utf8'))).toEqual(singleRecord)
})
