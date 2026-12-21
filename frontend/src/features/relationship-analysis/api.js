import { http } from '../../shared/http/client'

export async function readRelationshipWeights() {
  return (await http.get('/relationship-weights')).data
}

export async function saveRelationshipWeights(weights) {
  return (await http.post('/relationship-weights', { weights })).data
}

export async function readRelationshipAnalysis(id, dataVersion, weightVersion) {
  return (await http.get(`/datasets/${id}/relationship-analysis`, {
    params: { data_version: dataVersion, weight_version: weightVersion },
  })).data
}
