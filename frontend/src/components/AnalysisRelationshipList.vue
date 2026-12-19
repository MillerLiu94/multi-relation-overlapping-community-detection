<script setup>
import { computed, ref, watch } from 'vue'

const props = defineProps({ result: { type: Object, required: true } })
const page = ref(1)
const type = ref('')
const query = ref('')
const pageSize = 20
const filtered = computed(() => {
  const term = query.value.trim().toLowerCase()
  return props.result.relationships.filter(row =>
    (!type.value || row.type === type.value) && (!term || row.people.some(person =>
      person.label.toLowerCase().includes(term) || person.id.toLowerCase().includes(term)
    ))
  )
})
const groups = computed(() => {
  const pairs = new Map()
  for (const row of filtered.value) {
    const key = row.people.map(person => person.id).sort().join('|')
    if (!pairs.has(key)) pairs.set(key, { people: row.people, relationships: [] })
    pairs.get(key).relationships.push(row)
  }
  return [...pairs.values()].sort((a, b) =>
    a.people.map(person => person.label).join('|').localeCompare(b.people.map(person => person.label).join('|'))
  )
})
const visible = computed(() => groups.value.slice((page.value - 1) * pageSize, page.value * pageSize))
watch([type, query, () => props.result.data_version], () => { page.value = 1 })
</script>

<template>
  <section aria-label="人物配對與證據" class="analysis-list stack gap-3">
    <div class="list-heading cluster cluster-between">
      <h3>人物間的關係</h3>
      <div class="pair-summary cluster" aria-live="polite">
        <span><strong>{{ groups.length }}</strong> 組人物配對</span>
        <i aria-hidden="true"></i>
        <span><template v-if="filtered.length !== result.relationships.length">符合 {{ filtered.length }} 筆 · </template>共 {{ result.relationships.length }} 筆分析關係</span>
      </div>
    </div>
    <div v-if="result.relationships.length" class="analysis-filters filters">
      <label class="analysis-search field">
        <span class="field-label">搜尋人物</span>
        <el-input v-model="query" placeholder="姓名或 URI" aria-label="搜尋分析人物" clearable />
      </label>
      <div class="analysis-filter field">
        <span class="field-label">關係類型</span>
        <el-select v-model="type" aria-label="關係類型" :empty-values="[null, undefined]">
          <el-option value="" label="全部關係" />
          <el-option v-for="(item, id) in result.relation_types" :key="id" :value="id" :label="`${id} ${item.label}`" />
        </el-select>
      </div>
    </div>
    <el-empty v-if="!visible.length" :image-size="65"
      :description="result.relationships.length ? '找不到符合條件的配對' : '沒有具備證據的人物配對'" />
    <div v-else class="pair-cards" role="list">
      <article v-for="group in visible" :key="group.people.map(person => person.id).join('|')"
        class="pair-card" role="listitem">
        <h4 class="pair-title">{{ group.people[0].label }} ↔ {{ group.people[1].label }}</h4>
        <div class="relation-list stack gap-1">
          <div v-for="row in group.relationships" :key="row.type" class="relation-item">
            <p class="relation-summary cluster">
              <strong>{{ row.type }} {{ result.relation_types[row.type].label }}</strong>
              <span class="relation-weight">權重 {{ row.weight }}</span>
            </p>
            <ul class="evidence-list">
              <li v-for="item in row.evidence" :key="JSON.stringify(item.facts)">
                <details v-if="item.facts.length || item.entity" class="analysis-evidence">
                  <summary><strong class="evidence-label">{{ item.label }}</strong></summary>
                  <div class="analysis-evidence-body">
                    <code v-if="item.entity" class="evidence-uri">{{ item.entity.id }}</code>
                    <span v-for="fact in item.facts" :key="JSON.stringify(fact)" class="analysis-fact">
                      {{ fact.subject.label }} → {{ fact.object.label }} <code>{{ fact.predicate }}</code>
                    </span>
                  </div>
                </details>
                <strong v-else class="evidence-label">{{ item.label }}</strong>
              </li>
            </ul>
          </div>
        </div>
        <details class="pair-uris">
          <summary>人物 URI</summary>
          <ul><li v-for="person in group.people" :key="person.id">{{ person.label }}：<code>{{ person.id }}</code></li></ul>
        </details>
      </article>
    </div>
    <el-pagination v-if="groups.length > pageSize" v-model:current-page="page"
      :page-size="pageSize" :total="groups.length" layout="prev, pager, next" :pager-count="5" />
  </section>
</template>

<style scoped>
.analysis-list { max-width: 56rem; }
.list-heading { align-items: baseline; row-gap: var(--space-2); column-gap: var(--space-4); }
.list-heading h3 { margin: 0; font-size: var(--text-lg); line-height: 1.3; }
.pair-summary { align-items: baseline; row-gap: var(--space-1); column-gap: var(--space-2); color: var(--muted); font-size: var(--text-sm); }
.pair-summary strong { color: var(--ink); font-size: var(--text-base); font-variant-numeric: tabular-nums; }
.pair-summary i { width: 1px; height: 1rem; margin: 0 .35rem; background: var(--line); align-self: center; }
.analysis-filters { max-width: 40rem; }
.pair-cards { display: grid; margin: 0; padding: 0; }
.pair-card { display: block; box-sizing: border-box; padding: .8rem 0; min-width: 0; }
.pair-card + .pair-card { border-top: 1px solid var(--line); }
.pair-title { margin: 0 0 .2rem; font-size: var(--text-base); font-weight: 650; overflow-wrap: anywhere; }
.relation-item { min-width: 0; }
.relation-summary { margin: 0; align-items: baseline; row-gap: var(--space-1); }
.relation-summary strong { font-weight: 600; }
.relation-weight { color: var(--muted); font-size: var(--text-sm); font-variant-numeric: tabular-nums; }
.evidence-list { display: grid; gap: 0; margin: .05rem 0 0; padding: 0; list-style: none; }
.evidence-list li { min-width: 0; font-size: var(--text-sm); overflow-wrap: anywhere; }
.evidence-label { font-weight: 500; }
.analysis-evidence summary, .pair-uris summary {
  display: inline-flex; align-items: center; gap: .3rem; width: fit-content; min-height: 1.75rem;
  padding: .05rem 0; list-style: none; cursor: pointer;
}
.analysis-evidence summary { color: var(--ink); }
.pair-uris summary { color: var(--muted); font-size: var(--text-xs); }
.analysis-evidence summary::-webkit-details-marker, .pair-uris summary::-webkit-details-marker { display: none; }
.analysis-evidence summary::before, .pair-uris summary::before {
  content: '▸'; color: var(--muted); font-size: var(--text-xs); line-height: 1;
  transition: transform .15s ease, color .15s ease;
}
.analysis-evidence summary:hover, .pair-uris summary:hover,
.analysis-evidence[open] > summary, .pair-uris[open] > summary { color: var(--accent); }
.analysis-evidence summary:hover::before, .pair-uris summary:hover::before,
.analysis-evidence[open] > summary::before, .pair-uris[open] > summary::before { color: var(--accent); }
.analysis-evidence[open] > summary::before, .pair-uris[open] > summary::before { transform: rotate(90deg); }
.analysis-evidence-body, .pair-uris ul { font-size: var(--text-xs); }
.analysis-evidence-body { padding: 0 0 .25rem .95rem; }
.analysis-evidence code, .pair-uris code { color: var(--muted); overflow-wrap: anywhere; }
.evidence-uri { display: block; margin: .1rem 0 .15rem; }
.analysis-fact { display: block; overflow-wrap: anywhere; color: var(--muted); }
.analysis-fact code { color: inherit; }
.pair-uris { margin-top: .2rem; }
.pair-uris ul { margin: .1rem 0 0; padding-left: 1.1rem; }
@media (max-width: 620px) {
  .analysis-evidence summary, .pair-uris summary { min-height: 2rem; }
}
@media (prefers-reduced-motion: reduce) {
  .analysis-evidence summary::before, .pair-uris summary::before { transition: none; }
}
</style>
