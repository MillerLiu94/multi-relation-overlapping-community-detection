import { onScopeDispose, reactive } from 'vue'
import { readInferenceJobs, readJobs, readLattices, readValidations } from './api.js'
import { inferenceStatus, latticeStatus, validationStatus } from './flowStatus.js'

const valueOf = result => result.status === 'fulfilled' ? result.value : null
const failed = result => result.status === 'rejected'

export function useResearchFlow(id) {
  const statuses = reactive({ validation: 'loading', inference: 'loading', lattice: 'loading' })
  let request = 0
  let active = true

  onScopeDispose(() => {
    active = false
    request += 1
  })

  async function refresh() {
    const current = ++request
    const results = await Promise.allSettled([
      readValidations(id),
      readInferenceJobs(id),
      readLattices(id),
      readJobs(id),
    ])
    if (!active || current !== request) return
    const [validationResult, inferenceResult, latticesResult, jobsResult] = results
    const validation = valueOf(validationResult)
    const validationFailed = failed(validationResult)
    const inference = valueOf(inferenceResult)
    const inferenceFailed = failed(inferenceResult)
    const lattices = valueOf(latticesResult)
    const latticesFailed = failed(latticesResult)
    const jobs = valueOf(jobsResult) ?? []
    const jobsFailed = failed(jobsResult)

    statuses.validation = validationFailed ? 'unknown' : validationStatus(validation)
    statuses.inference = inferenceFailed ? 'unknown' : inferenceStatus(inference)
    statuses.lattice = validationFailed || latticesFailed || jobsFailed
      ? 'unknown'
      : latticeStatus({ validation, lattices, jobs })
  }

  return { statuses, refresh }
}
