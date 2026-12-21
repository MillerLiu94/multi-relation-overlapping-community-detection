import { http } from '../../shared/http/client'

export async function listDatasets() { return (await http.get('/datasets')).data }
export async function readDataset(id) { return (await http.get(`/datasets/${id}`)).data }
export async function readTables(id) { return (await http.get(`/datasets/${id}/tables`)).data }
export async function readGraph(id) { return (await http.get(`/datasets/${id}/graph`)).data }
