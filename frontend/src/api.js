import axios from 'axios'

const http = axios.create({ baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api' })

export async function listDatasets() { return (await http.get('/datasets')).data }
export async function createDataset(config) { return (await http.post('/datasets', config)).data }
export async function deleteDataset(id) { return (await http.delete(`/datasets/${id}`)).data }
export async function readDataset(id) { return (await http.get(`/datasets/${id}`)).data }
export async function readTables(id) { return (await http.get(`/datasets/${id}/tables`)).data }
export async function readGraph(id) { return (await http.get(`/datasets/${id}/graph`)).data }
export function errorMessage(error) {
  const detail = error.response?.data?.detail
  return typeof detail === 'string' ? detail : JSON.stringify(detail || error.message)
}

export async function readValidations(id) { return (await http.get(`/datasets/${id}/validations`)).data }
export async function validateDataset(id) { return (await http.post(`/datasets/${id}/validations`)).data }
export async function createLattices(id) { return (await http.post(`/datasets/${id}/jobs`)).data }
export async function readJobs(id) { return (await http.get(`/datasets/${id}/jobs`)).data }
export async function cancelJob(id, jobId) { return (await http.post(`/datasets/${id}/jobs/${jobId}/cancel`)).data }
export async function readLattices(id) { return (await http.get(`/datasets/${id}/lattices`)).data }

export async function readHistory(id) { return (await http.get(`/datasets/${id}/history`)).data }
export async function readVersion(id, version) { return (await http.get(`/datasets/${id}/versions/${version}`)).data }

const inferenceJobsPath = id => `/datasets/${id}/inference-jobs`
export async function readInferenceSchemas() { return (await http.get('/inference-schemas')).data }
export async function readInferenceJobs(id) { return (await http.get(inferenceJobsPath(id))).data }
export async function startInferenceJob(id, input) { return (await http.post(inferenceJobsPath(id), input)).data }
export async function replayInferenceJob(id, jobId) {
  return (await http.post(`${inferenceJobsPath(id)}/${jobId}/replay`)).data
}
export async function cancelInferenceJob(id, jobId) {
  return (await http.post(`${inferenceJobsPath(id)}/${jobId}/cancel`)).data
}
export async function readInferenceResult(id, jobId) {
  return (await http.get(`${inferenceJobsPath(id)}/${jobId}/result`)).data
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

export async function readPersonRelationships(id, ruleVersion, dataVersion) {
  return (await http.get(`/datasets/${id}/person-relationships`, {
    params: { rule_version: ruleVersion, data_version: dataVersion },
  })).data
}

export async function readRelationshipWeights() {
  return (await http.get('/relationship-weights')).data
}

export async function saveRelationshipWeights(weights) {
  return (await http.post('/relationship-weights', { weights })).data
}

export async function readRelationshipAnalysis(id, dataVersion, weightVersion) {
  return (await http.get('/datasets/' + id + '/relationship-analysis', {
    params: { data_version: dataVersion, weight_version: weightVersion },
  })).data
}
