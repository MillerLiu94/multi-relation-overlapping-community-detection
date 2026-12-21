import { http } from '../../shared/http/client'

export async function readValidations(id) {
  return (await http.get(`/datasets/${id}/validations`)).data
}

export async function validateDataset(id) {
  return (await http.post(`/datasets/${id}/validations`)).data
}
