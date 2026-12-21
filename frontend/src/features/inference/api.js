import { http } from '../../shared/http/client'

const inferenceJobsPath = id => `/datasets/${id}/inference-jobs`

export async function readInferenceSchemas() {
  return (await http.get('/inference-schemas')).data
}

export async function readInferenceJobs(id) {
  return (await http.get(inferenceJobsPath(id))).data
}

export async function startInferenceJob(id, input) {
  return (await http.post(inferenceJobsPath(id), input)).data
}

export async function replayInferenceJob(id, jobId) {
  return (await http.post(`${inferenceJobsPath(id)}/${jobId}/replay`)).data
}

export async function cancelInferenceJob(id, jobId) {
  return (await http.post(`${inferenceJobsPath(id)}/${jobId}/cancel`)).data
}

export async function readInferenceResult(id, jobId) {
  return (await http.get(`${inferenceJobsPath(id)}/${jobId}/result`)).data
}

export async function readDatasetVersions(id) {
  const history = (await http.get(`/datasets/${id}/history`)).data
  return { currentVersion: history.current_version, versions: history.versions }
}

export async function readStageWeights(id, jobId, stage) {
  return (await http.get(`${inferenceJobsPath(id)}/${jobId}/stage-weights/${stage}`)).data
}

export async function readStageWeightComparison(id, jobId, stages, people = []) {
  const params = new URLSearchParams()
  stages.forEach(stage => params.append('stage', stage))
  people.forEach(person => params.append('person', person))
  return (await http.get(`${inferenceJobsPath(id)}/${jobId}/stage-weight-comparison`, { params })).data
}

const formalWeightExperimentsPath = (id, jobId) =>
  `${inferenceJobsPath(id)}/${jobId}/formal-weight-experiments`

export async function createFormalWeightExperiment(id, jobId, stages, people = []) {
  const input = { stages }
  if (people.length === 2) input.people = people
  return (await http.post(formalWeightExperimentsPath(id, jobId), input)).data
}

export async function listFormalWeightExperiments(id, jobId) {
  return (await http.get(formalWeightExperimentsPath(id, jobId))).data
}

export async function readFormalWeightExperiment(id, jobId, experimentId) {
  return (await http.get(`${formalWeightExperimentsPath(id, jobId)}/${experimentId}`)).data
}

export async function downloadFormalWeightExperiment(id, jobId, experimentId) {
  return (await http.get(`${formalWeightExperimentsPath(id, jobId)}/${experimentId}/download`, {
    responseType: 'blob',
  })).data
}
