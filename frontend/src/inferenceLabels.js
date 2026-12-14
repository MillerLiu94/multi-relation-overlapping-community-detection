export const stageLabels = {
  S0: 'S0 原始 RDF', S1: 'S1 標準 RDFS', S2: 'S2 規則後 RDFS',
}

export const inferenceSourceLabels = {
  raw: '原始 RDF', schema: '固定 Schema', 'standard-rdfs': '標準 RDFS',
  'custom-rules': '自訂規則', 'post-rules-rdfs': '規則後 RDFS',
}

export const inferenceStatusLabels = {
  waiting: '等待中', running: '執行中', completed: '已完成',
  cancelled: '已取消', failed: '失敗',
}

export const inferenceModeLabels = {
  'standard-rdfs': '標準 RDFS', 'rdfs-with-custom-rules': 'RDFS 加自訂規則',
}

export function shortVersion(value) {
  return value ? value.slice(0, 12) : ''
}

export function formatInferenceTime(value) {
  if (!value) return ''
  return new Date(value).toLocaleString('zh-TW', {
    year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit', hour12: false,
  })
}

export function personLabel({ id, label }) {
  return label === id ? id.split(/[/#:]/).filter(Boolean).at(-1) || id : label
}
