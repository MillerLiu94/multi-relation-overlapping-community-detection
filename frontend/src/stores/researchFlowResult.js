export function createInferenceResultSync({
  api, resources, datasetId, selectedInferenceJob, inferenceResult,
}) {
  let loadedJobId = ''
  let loadingJobId = ''

  async function sync() {
    const job = selectedInferenceJob.value
    if (!job || job.status !== 'completed') {
      resources.start('result')
      inferenceResult.value = null
      loadedJobId = ''
      loadingJobId = ''
      resources.errors.inferenceResult = ''
      return
    }
    if (loadedJobId === job.id || loadingJobId === job.id) return
    const handle = resources.start('result')
    loadingJobId = job.id
    try {
      const saved = await api.readInferenceResult(datasetId.value, job.id)
      if (resources.isStale(handle)) return
      inferenceResult.value = saved
      loadedJobId = job.id
      resources.errors.inferenceResult = ''
    } catch (failure) {
      if (!resources.isStale(handle)) {
        resources.errors.inferenceResult = api.errorMessage(failure)
        inferenceResult.value = null
        loadedJobId = ''
      }
    } finally {
      if (!resources.isStale(handle)) loadingJobId = ''
    }
  }

  function reset() {
    loadedJobId = ''
    loadingJobId = ''
  }

  return { sync, reset }
}
