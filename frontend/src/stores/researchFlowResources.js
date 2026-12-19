import { computed, reactive, ref } from 'vue'
import { inferenceStatus, latticeStatus, validationStatus } from '../flowStatus.js'

export const ACTIVE_JOB_STATUSES = ['waiting', 'running']
export const isActiveJob = job => ACTIVE_JOB_STATUSES.includes(job?.status)

export function createResearchFlowResources(api) {
  const validation = ref(null)
  const inferenceJobs = ref([])
  const latticeResult = ref(null)
  const latticeJobs = ref([])
  const errors = reactive({ validation: '', inference: '', inferenceResult: '', lattice: '', latticeJobs: '' })
  const loaded = reactive({ validation: false, inference: false, lattice: false, latticeJobs: false })
  const tokens = { validation: 0, inference: 0, lattice: 0, jobs: 0, result: 0 }
  let generation = 0

  const latestLatticeJob = computed(() => latticeJobs.value[0] || null)
  const statuses = computed(() => ({
    validation: !loaded.validation ? 'loading'
      : errors.validation ? 'unknown' : validationStatus(validation.value),
    inference: !loaded.inference ? 'loading'
      : errors.inference ? 'unknown' : inferenceStatus(inferenceJobs.value),
    lattice: (!loaded.validation || !loaded.lattice || !loaded.latticeJobs) ? 'loading'
      : errors.validation || errors.lattice || errors.latticeJobs ? 'unknown'
        : latticeStatus({ validation: validation.value, lattices: latticeResult.value, jobs: latticeJobs.value }),
  }))

  const errorKey = key => key === 'jobs' ? 'latticeJobs' : key
  const start = key => ({ key, gen: generation, token: ++tokens[key] })
  const isStale = handle =>
    handle.gen !== generation || handle.token !== tokens[handle.key]
  const currentGeneration = () => generation

  function invalidate() {
    generation += 1
    for (const key of Object.keys(tokens)) tokens[key] += 1
  }

  function reset() {
    invalidate()
    validation.value = null
    inferenceJobs.value = []
    latticeResult.value = null
    latticeJobs.value = []
    for (const key of Object.keys(errors)) errors[key] = ''
    for (const key of Object.keys(loaded)) loaded[key] = false
  }

  async function fetchInto(key, target, request, after) {
    const handle = start(key)
    try {
      const data = await request()
      if (isStale(handle)) return false
      target.value = data
      errors[errorKey(key)] = ''
      loaded[errorKey(key)] = true
      if (after) await after()
      return true
    } catch (failure) {
      if (!isStale(handle)) {
        errors[errorKey(key)] = api.errorMessage(failure)
        loaded[errorKey(key)] = true
      }
      return false
    }
  }

  const fetchValidation = id =>
    fetchInto('validation', validation, () => api.readValidations(id))
  const fetchInferenceJobs = (id, after) =>
    fetchInto('inference', inferenceJobs, () => api.readInferenceJobs(id), after)
  const fetchLattices = id =>
    fetchInto('lattice', latticeResult, () => api.readLattices(id))
  const fetchLatticeJobs = (id, after) =>
    fetchInto('jobs', latticeJobs, () => api.readJobs(id), after)

  return {
    validation, inferenceJobs, latticeResult, latticeJobs, errors, loaded, statuses,
    latestLatticeJob, fetchValidation, fetchInferenceJobs, fetchLattices,
    fetchLatticeJobs, start, isStale, currentGeneration, reset,
  }
}
