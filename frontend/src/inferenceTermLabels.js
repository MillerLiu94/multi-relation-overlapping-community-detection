const prefixes = [
  ['http://www.w3.org/1999/02/22-rdf-syntax-ns#', 'rdf:'],
  ['http://www.w3.org/2000/01/rdf-schema#', 'rdfs:'],
  ['http://www.w3.org/2002/07/owl#', 'owl:'],
  ['http://www.w3.org/2001/XMLSchema#', 'xsd:'],
  ['http://xmlns.com/foaf/0.1/', 'foaf:'],
  ['http://purl.org/vocab/aiiso/schema#', 'aiiso:'],
  ['http://purl.org/vocab/relationship/', 'rel:'],
  ['https://example.org/national-science/', 'ex:'],
]

export function literalValue(term) {
  if (!term.startsWith('"')) return ''
  const match = term.match(/^"((?:[^"\\]|\\.)*)"/)
  return match ? match[1].replace(/\\"/g, '"').replace(/\\\\/g, '\\') : term
}

export function stripUri(term) {
  return term.startsWith('<') && term.endsWith('>') ? term.slice(1, -1) : term
}

export function prefixedName(uri) {
  for (const [namespace, prefix] of prefixes) {
    if (uri.startsWith(namespace)) return prefix + uri.slice(namespace.length)
  }
  return uri
}

export function termInfo(term, entityMap = new Map()) {
  if (term.startsWith('"')) {
    return { label: literalValue(term), title: term, raw: term }
  }
  const uri = stripUri(term)
  const prefixed = prefixedName(uri)
  const entity = entityMap.get(uri)
  const named = entity?.label && entity.label !== uri
  return {
    label: named ? entity.label : prefixed,
    title: named ? `${entity.label} · ${uri}` : uri,
    raw: term,
  }
}

export function predicateInfo(term, vocabulary = {}) {
  const uri = stripUri(term)
  const prefixed = prefixedName(uri)
  const label = vocabulary[prefixed]
  return {
    label: prefixed,
    title: label ? `${label} · ${uri}` : uri,
    raw: term,
  }
}
