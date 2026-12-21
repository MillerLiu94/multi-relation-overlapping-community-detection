export const stageLabels = {
  S0: 'S0 原始 RDF', S1: 'S1 標準 RDFS', S2: 'S2 規則後 RDFS',
}

export function availableStages(stages, job) {
  return Object.keys(stageLabels).filter(stage =>
    stages.includes(stage) && (stage !== 'S2' || job.mode === 'rdfs-with-custom-rules'))
}

export const inferenceSourceLabels = {
  raw: '原始 RDF', schema: '固定 Schema', 'standard-rdfs': '標準 RDFS',
  'custom-rules': '自訂規則', 'post-rules-rdfs': '規則後 RDFS',
}

export function personLabel({ id, label }) {
  return label === id ? id.split(/[/#:]/).filter(Boolean).at(-1) || id : label
}
