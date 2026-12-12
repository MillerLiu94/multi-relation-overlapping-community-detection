/** Shared navigation helpers for the dataset menu introduced in the 2026-12-11 redesign. */
export async function openDataset(page, id) {
  await page.goto('/')
  await page.getByRole('button', { name: '資料集庫' }).click()
  await page.locator(`[role="option"][data-dataset-id="${id}"]`).click()
}

export async function openDatasetTab(page, id, tab) {
  await openDataset(page, id)
  await page.getByRole('tab', { name: tab }).click()
}
