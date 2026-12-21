import { http } from '../../shared/http/client'

export async function readHistory(id) {
  return (await http.get(`/datasets/${id}/history`)).data
}

export async function readVersion(id, version) {
  return (await http.get(`/datasets/${id}/versions/${version}`)).data
}
