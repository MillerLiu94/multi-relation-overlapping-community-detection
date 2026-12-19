import { computed, ref } from 'vue'
import { defineStore } from 'pinia'
import * as api from '../api'
import { createResearchFlowResources, isActiveJob } from './researchFlowResources.js'
import { createInferenceResultSync } from './researchFlowResult.js'

const message = failure => api.errorMessage(failure)

export const useResearchFlowStore = defineStore('researchFlow', () => {
  const resources = createResearchFlowResources(api)
  const {
    validation, inferenceJobs, latticeResult, latticeJobs, errors, loaded, statuses,
    latestLatticeJob,
  } = resources
  const datasetId = ref(null)
  const selectedInferenceJobId = ref('')
  const inferenceResult = ref(null)
  let timer = null

  const selectedInferenceJob = computed(() => inferenceJobs.value.find(job => job.id === selectedInferenceJobId.value) || null)
  const resultSync = createInferenceResultSync({ api, resources, datasetId, selectedInferenceJob, inferenceResult })
  const hasActiveJobs = () => inferenceJobs.value.some(isActiveJob) || latticeJobs.value.some(isActiveJob)

  function clearPoll() {
    if (timer !== null) clearTimeout(timer)
    timer = null
  }

  function schedulePoll() {
    clearPoll()
    if (datasetId.value && hasActiveJobs()) timer = setTimeout(poll, 1000)
  }

  async function poll() {
    timer = null
    const current = resources.currentGeneration()
    if (!datasetId.value) return
    const tasks = []
    if (inferenceJobs.value.some(isActiveJob)) tasks.push(loadInferenceJobs())
    if (latticeJobs.value.some(isActiveJob)) tasks.push(loadLatticeJobs())
    await Promise.all(tasks)
    if (current === resources.currentGeneration()) schedulePoll()
  }

  async function loadInferenceJobs() {
    const id = datasetId.value
    if (!id) return false
    return resources.fetchInferenceJobs(id, async () => {
      if (!selectedInferenceJobId.value
          || !inferenceJobs.value.some(job => job.id === selectedInferenceJobId.value)) {
        selectedInferenceJobId.value = inferenceJobs.value[0]?.id ?? ''
      }
      await resultSync.sync()
    })
  }

  async function loadLatticeJobs() {
    const id = datasetId.value
    if (!id) return false
    const previous = latestLatticeJob.value
    return resources.fetchLatticeJobs(id, async () => {
      const latest = latestLatticeJob.value
      if (latest?.status === 'completed' && isActiveJob(previous)) {
        await Promise.all([resources.fetchLattices(id), resources.fetchValidation(id)])
      }
    })
  }

  async function selectInferenceJob(jobId) {
    if (selectedInferenceJobId.value === jobId) return
    selectedInferenceJobId.value = jobId
    await resultSync.sync()
  }

  async function refresh() {
    const id = datasetId.value
    if (!id) return
    const current = resources.currentGeneration()
    await Promise.all([
      resources.fetchValidation(id), loadInferenceJobs(),
      resources.fetchLattices(id), loadLatticeJobs(),
    ])
    if (current === resources.currentGeneration()) schedulePoll()
  }

  async function refreshValidation() {
    return datasetId.value ? resources.fetchValidation(datasetId.value) : false
  }

  async function refreshInferenceJobs() {
    await loadInferenceJobs()
    schedulePoll()
  }

  async function validate() {
    try {
      const result = await api.validateDataset(datasetId.value)
      errors.validation = ''
      await resources.fetchValidation(datasetId.value)
      return result
    } catch (failure) {
      errors.validation = message(failure)
      throw failure
    }
  }

  async function submitInference(input) {
    try {
      const job = await api.startInferenceJob(datasetId.value, input)
      selectedInferenceJobId.value = job.id
      errors.inference = ''
      await loadInferenceJobs()
      await resultSync.sync()
      schedulePoll()
      return job
    } catch (failure) {
      errors.inference = message(failure)
      throw failure
    }
  }

  async function cancelInferenceJob() {
    try {
      const job = await api.cancelInferenceJob(datasetId.value, selectedInferenceJobId.value)
      inferenceJobs.value = inferenceJobs.value.map(item => item.id === job.id ? job : item)
      await loadInferenceJobs()
      schedulePoll()
      return job
    } catch (failure) {
      errors.inference = message(failure)
      throw failure
    }
  }

  async function replayInferenceJob() {
    try {
      const job = await api.replayInferenceJob(datasetId.value, selectedInferenceJobId.value)
      selectedInferenceJobId.value = job.id
      inferenceResult.value = null
      resultSync.reset()
      await loadInferenceJobs()
      schedulePoll()
      return job
    } catch (failure) {
      errors.inference = message(failure)
      throw failure
    }
  }

  async function createLattices() {
    try {
      const job = await api.createLattices(datasetId.value)
      latticeJobs.value = [job, ...latticeJobs.value.filter(item => item.id !== job.id)]
      errors.lattice = ''
      loaded.latticeJobs = true
      schedulePoll()
      return job
    } catch (failure) {
      errors.lattice = message(failure)
      throw failure
    }
  }

  async function cancelLatticeJob(jobId) {
    try {
      const job = await api.cancelJob(datasetId.value, jobId)
      latticeJobs.value = latticeJobs.value.map(item => item.id === job.id ? job : item)
      await loadLatticeJobs()
      schedulePoll()
      return job
    } catch (failure) {
      errors.lattice = message(failure)
      throw failure
    }
  }

  function dispose(expectedId) {
    if (expectedId && expectedId !== datasetId.value) return
    clearPoll()
    resources.reset()
    datasetId.value = null
    selectedInferenceJobId.value = ''
    inferenceResult.value = null
    resultSync.reset()
  }

  async function initialize(id) {
    dispose()
    datasetId.value = id
    await refresh()
  }

  return {
    datasetId, validation, inferenceJobs, selectedInferenceJobId, inferenceResult,
    latticeResult, latticeJobs, errors, loaded, statuses, selectedInferenceJob,
    latestLatticeJob, initialize, dispose, refresh, refreshValidation, refreshInferenceJobs,
    validate, selectInferenceJob, submitInference, cancelInferenceJob, replayInferenceJob,
    createLattices, cancelLatticeJob,
  }
})
