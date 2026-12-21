import { computed, onMounted, onScopeDispose, ref, watch } from 'vue'
import { cancelInferenceJob, readDatasetVersions, readInferenceJobs, readInferenceResult,
  readInferenceSchemas, replayInferenceJob, startInferenceJob } from './api'
import { errorMessage } from '../../shared/http/client'
import { useLatestRequest } from '../../shared/request/useLatestRequest'

const isPending = job => job?.status === 'waiting' || job?.status === 'running'

export function useInference(datasetId) {
  const settings = useLatestRequest()
  const jobList = useLatestRequest()
  const output = useLatestRequest()
  const version = ref('')
  const schemaIndex = ref(null)
  const mode = ref('standard-rdfs')
  const selected = ref('')
  const action = ref('')
  const actionError = ref('')
  const versions = computed(() => settings.data.value?.versions ?? [])
  const schemas = computed(() => settings.data.value?.schemas ?? [])
  const jobs = computed(() => jobList.data.value ?? [])
  const selectedJob = computed(() => jobs.value.find(job => job.id === selected.value))
  const completedId = computed(() => selectedJob.value?.status === 'completed' ? selected.value : '')
  const canCancel = computed(() => isPending(selectedJob.value) &&
    !selectedJob.value.cancellation_requested && !action.value)
  const error = computed(() => actionError.value || jobList.error.value ||
    settings.error.value || output.error.value)
  let active = true
  let timer

  async function refreshJobs() {
    clearTimeout(timer)
    const records = await jobList.load(() => readInferenceJobs(datasetId))
    if (!records || !active) return
    if (!selected.value) selected.value = records[0]?.id ?? ''
    if (records.some(isPending)) timer = setTimeout(refreshJobs, 1000)
  }

  async function loadSettings() {
    const options = await settings.load(async () => {
      const [versionOptions, schemas] = await Promise.all([
        readDatasetVersions(datasetId), readInferenceSchemas(),
      ])
      return {
        currentVersion: versionOptions.currentVersion,
        versions: versionOptions.versions,
        schemas,
      }
    })
    if (!options || !active) return
    version.value = versions.value.includes(options.currentVersion) ? options.currentVersion : ''
    schemaIndex.value = schemas.value.length ? 0 : null
    await refreshJobs()
  }

  async function updateJob(name, change) {
    if (action.value) return
    action.value = name
    actionError.value = ''
    try {
      const job = await change()
      if (!active) return
      if (name !== 'cancel') selected.value = job.id
      await refreshJobs()
    } catch (failure) {
      if (active) actionError.value = errorMessage(failure)
    } finally {
      if (active) action.value = ''
    }
  }

  function submit() {
    const schema = schemas.value[schemaIndex.value]
    if (!schema || !version.value) return
    return updateJob('submit', () => startInferenceJob(datasetId, {
      data_version: version.value, schema_id: schema.id, schema_version: schema.version,
      mode: mode.value,
    }))
  }

  function cancelSelectedJob() {
    if (canCancel.value) {
      return updateJob('cancel', () => cancelInferenceJob(datasetId, selected.value))
    }
  }

  function replaySelectedJob() {
    if (completedId.value) {
      return updateJob('replay', () => replayInferenceJob(datasetId, completedId.value))
    }
  }

  watch(completedId, id => {
    output.clear()
    if (id) output.load(() => readInferenceResult(datasetId, id))
  })
  onMounted(loadSettings)
  onScopeDispose(() => {
    active = false
    clearTimeout(timer)
  })

  return {
    versions, version, mode, schemas, schemaIndex, jobs, selected, selectedJob, completedId,
    result: output.data, loading: settings.loading, error, action, canCancel,
    refreshJobs, submit, cancelSelectedJob, replaySelectedJob,
  }
}
