import { http } from '../../shared/http/client'

export async function readPersonRelationships(id, ruleVersion, dataVersion) {
  return (await http.get(`/datasets/${id}/person-relationships`, {
    params: { rule_version: ruleVersion, data_version: dataVersion },
  })).data
}
