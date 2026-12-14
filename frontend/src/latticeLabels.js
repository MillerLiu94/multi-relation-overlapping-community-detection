const roleNames = { 'role:Student': '學生', 'role:Teacher': '教師' }

export function attributeLabel(value) {
  const text = String(value)
  if (roleNames[text]) return roleNames[text]
  const [prefix, ...rest] = text.split(':')
  if (prefix === 'interest') return `興趣：${rest.join(':')}`
  if (prefix === 'expertise') return `專長：${rest.join(':')}`
  return text
}

export function createEntityLabels(entities) {
  const labels = new Map((entities || []).map(entity => [entity.id, entity.label]))
  return uri => {
    const text = String(uri)
    return labels.get(text) || text.split('/').filter(Boolean).at(-1) || text
  }
}

export function conceptSummary(concept, labelOf) {
  const objectNames = concept.objects.map(labelOf)
  const attributes = concept.attributes.map(attributeLabel)
  const objects = objectNames.length
    ? `${objectNames.slice(0, 3).join('、')}${objectNames.length > 3 ? ` 等 ${objectNames.length} 個` : ''}`
    : '空集合'
  const attributeText = attributes.length
    ? `${attributes.slice(0, 2).join('、')}${attributes.length > 2 ? ` 等 ${attributes.length} 項` : ''}`
    : '無共同屬性'
  return `${objects} · ${attributeText}`
}
