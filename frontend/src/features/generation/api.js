import { http } from '../../shared/http/client'

export async function createDataset(config) {
  return (await http.post('/datasets', config)).data
}
