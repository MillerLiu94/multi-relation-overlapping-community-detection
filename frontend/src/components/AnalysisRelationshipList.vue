<script setup>
import { computed, ref, watch } from 'vue'

const props = defineProps({ result: { type: Object, required: true } })
const page = ref(1)
const type = ref('')
const query = ref('')
const pageSize = 20
const shortId = id => id.split(/[\/#:]/).filter(Boolean).at(-1) || id
const evidenceLabel = type => ({ R1: '共同課程證據', R2: '共同社團證據', R3: '好友關係證據', R4: '血緣證據' }[type] || '關係證據')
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
  <section aria-label="人物配對與證據" class="analysis-list">
    <div class="list-heading">
      <div>
        <h3>人物間的關係</h3>
        <p>同一對人物的多種連結會合併顯示，可展開各類關係查看來源證據。</p>
      </div>
      <div class="pair-summary" aria-live="polite">
        <strong>{{ groups.length }}</strong><span>組人物配對</span>
        <i aria-hidden="true"></i>
        <strong>{{ filtered.length }}</strong><span>項關係</span>
      </div>
    </div>
    <div v-if="result.relationships.length" class="analysis-filters">
      <label>搜尋人物
        <el-input v-model="query" placeholder="輸入姓名或 URI" aria-label="搜尋分析人物" clearable />
      </label>
      <div class="analysis-filter">
        <span>關係類型</span>
        <el-select v-model="type" aria-label="關係類型" :empty-values="[null, undefined]">
          <el-option value="" label="全部關係" />
          <el-option v-for="(item, id) in result.relation_types" :key="id" :value="id" :label="`${id} ${item.label}`" />
        </el-select>
      </div>
    </div>
    <p v-if="result.relationships.length" class="analysis-count" aria-live="polite">
      符合 {{ filtered.length }} 筆，共 {{ result.relationships.length }} 筆分析關係。
    </p>
    <el-empty v-if="!visible.length" :image-size="65"
      :description="result.relationships.length ? '找不到符合條件的配對' : '沒有具備證據的人物配對'" />
    <div v-else class="pair-cards" role="list">
      <article v-for="group in visible" :key="group.people.map(person => person.id).join('|')"
        class="pair-card" role="listitem">
        <h4 class="pair-title">{{ group.people[0].label }} ↔ {{ group.people[1].label }}</h4>
        <p class="person-identities">
          識別資訊：<span v-for="(person, index) in group.people" :key="person.id">
            <span v-if="index"> · </span>{{ person.label }}（<code :title="person.id">{{ shortId(person.id) }}</code>）
          </span>
        </p>
        <div class="relation-list">
          <div v-for="row in group.relationships" :key="row.type" class="relation-item">
            <p class="relation-summary"><strong>{{ row.type }} {{ result.relation_types[row.type].label }}</strong> · 權重 {{ row.weight }}</p>
            <p class="evidence-heading">{{ row.evidence.length }} 項關係證據 · {{ evidenceLabel(row.type) }}：</p>
            <ul class="evidence-list">
              <li v-for="item in row.evidence" :key="JSON.stringify(item.facts)">
                <strong>{{ item.label }}</strong> <code v-if="item.entity">{{ item.entity.id }}</code>
                <details v-if="item.facts.length" class="analysis-evidence">
                  <summary>查看原始事實</summary>
                  <span v-for="fact in item.facts" :key="JSON.stringify(fact)" class="analysis-fact">
                    {{ fact.subject.label }} → {{ fact.object.label }} <code>{{ fact.predicate }}</code>
                  </span>
                </details>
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
.analysis-list { display: grid; gap: .75rem; }
.list-heading { display: flex; justify-content: space-between; align-items: end; flex-wrap: wrap; gap: .6rem 1rem; }
.list-heading h3 { margin: .35rem 0 .15rem; }
.list-heading p { margin: 0; color: var(--muted); font-size: var(--text-sm); }
.pair-summary { display: flex; align-items: baseline; gap: .3rem; color: var(--muted); font-size: var(--text-sm); }
.pair-summary strong { color: var(--ink); font-size: 1.1rem; font-variant-numeric: tabular-nums; }
.pair-summary i { width: 1px; height: 1rem; margin: 0 .4rem; background: var(--line); }
.analysis-filters { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 12rem), 1fr)); gap: .65rem; max-width: 36rem; }
.analysis-filters label, .analysis-filter { display: grid; gap: .3rem; font-size: var(--text-sm); }
.analysis-count { margin: 0; color: var(--muted); font-size: var(--text-sm); }
.pair-cards { display: grid; grid-template-columns: minmax(0, 1fr); gap: .85rem; margin: 0; padding: 0; }
.pair-card { display: block; box-sizing: border-box; padding: 1rem 1.2rem; border: 1px solid var(--line); border-radius: 7px; background: var(--surface); }
.pair-title { margin: 0 0 .45rem; font-size: var(--text-md); }
.person-identities { margin: 0 0 .7rem; color: var(--muted); }
.person-identities code, .analysis-evidence code, .pair-uris code { color: inherit; overflow-wrap: anywhere; }
.relation-list { display: grid; gap: .55rem; }
.relation-item { min-width: 0; }
.relation-summary { margin: 0 0 .4rem; }
.evidence-heading { margin: 0 0 .25rem; }
.evidence-list, .pair-uris ul { margin: .25rem 0 .65rem; padding-left: 1.5rem; }
.evidence-list li { overflow-wrap: anywhere; }
.analysis-evidence, .pair-uris { margin-top: .25rem; font-size: var(--text-sm); }
.analysis-evidence summary, .pair-uris summary { cursor: pointer; width: fit-content; color: var(--accent); }
.analysis-evidence code { color: var(--muted); overflow-wrap: anywhere; }
.analysis-fact { display: block; overflow-wrap: anywhere; }
@media (max-width: 620px) {
  .pair-card { padding: .85rem; }
}
</style>
