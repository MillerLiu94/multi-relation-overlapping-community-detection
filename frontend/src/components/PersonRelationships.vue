<script setup>
import { computed, ref, watch } from 'vue'
import { errorMessage, readPersonRelationships } from '../api'

const PAGE_SIZE = 25
const BLOOD_RELATION_ID = 'https://example.org/national-science/bloodRelatedTo'
const props = defineProps({ id: { type: String, required: true }, active: Boolean })
const result = ref(null), loading = ref(false), error = ref('')
const ruleVersions = ref([]), dataVersions = ref([])
const selectedRuleVersion = ref(''), selectedDataVersion = ref('')
const currentPage = ref(1)
const searchQuery = ref(''), selectedTypeId = ref('')
const relationshipTypes = computed(() => [...new Map((result.value?.relationships || [])
  .map(relation => [relation.type.id, relation.type.label]))]
  .map(([id, label]) => ({ id, label })))
const filteredRelationships = computed(() => {
  const query = searchQuery.value.trim().toLowerCase()
  return (result.value?.relationships || []).filter(relation => {
    if (selectedTypeId.value && relation.type.id !== selectedTypeId.value) return false
    if (!query) return true
    const searchable = [
      ...relation.people.flatMap(person => [person.label, person.id, shortId(person.id)]),
      relation.type.label, relation.category.label, relation.supercategory?.label,
      ...relation.evidence.flatMap(item => [item.label, item.id]),
    ].filter(Boolean).join(' ').toLowerCase()
    return searchable.includes(query)
  })
})
const pageCount = computed(() => Math.max(1, Math.ceil(filteredRelationships.value.length / PAGE_SIZE)))
const pageRelationships = computed(() => filteredRelationships.value
  .slice((currentPage.value - 1) * PAGE_SIZE, currentPage.value * PAGE_SIZE))
const bloodPairCount = computed(() => {
  const pairs = new Set()
  for (const relation of result.value?.relationships || []) {
    if (relation.type.id === BLOOD_RELATION_ID || relation.category.id === BLOOD_RELATION_ID) {
      const personIds = relation.people.map(person => person.id).sort()
      pairs.add(JSON.stringify(personIds))
    }
  }
  return pairs.size
})
let request = 0
const statusText = value => ({ generated: '已生成', not_generated: '尚未生成', unknown: '生成狀態未知' }[value] || '')
const shortId = value => value.split(/[\/#:]/).filter(Boolean).at(-1) || value
const evidenceLabel = relation => relation.type.id === 'https://example.org/national-science/sharedCommunityWith'
  ? '共同社團證據' : '共同課程證據'
async function load() {
  const current = ++request
  currentPage.value = 1
  result.value = null; error.value = ''; loading.value = true
  try {
    const data = await readPersonRelationships(
      props.id, selectedRuleVersion.value || undefined, selectedDataVersion.value || undefined)
    if (current === request) {
      result.value = data
      ruleVersions.value = data.available_rule_versions
      dataVersions.value = data.available_data_versions
      selectedRuleVersion.value ||= data.rule_version
      selectedDataVersion.value ||= data.data_version
    }
  } catch (e) {
    if (current === request) error.value = errorMessage(e)
  } finally {
    if (current === request) loading.value = false
  }
}
function refreshLatest() {
  selectedDataVersion.value = ''
  load()
}
watch(() => [props.id, props.active], (next, previous = []) => {
  if (next[0] !== previous[0]) {
    selectedRuleVersion.value = ''; selectedDataVersion.value = ''
    searchQuery.value = ''; selectedTypeId.value = ''
  }
  request++
  result.value = null; error.value = ''; loading.value = false
  currentPage.value = 1
  if (next[1]) {
    selectedRuleVersion.value = ''; selectedDataVersion.value = ''
    load()
  }
}, { immediate: true })
watch(() => result.value?.relationships.length, () => {
  if (currentPage.value > pageCount.value) currentPage.value = 1
})
watch([searchQuery, selectedTypeId], () => { currentPage.value = 1 })
</script>

<template>
  <section aria-label="人物間關係" v-loading="loading">
    <div class="relationship-heading">
      <div><h3>人物間關係</h3><p>依選課與社團資料推導共同關係。</p></div>
      <el-button :loading="loading" @click="refreshLatest">重新計算</el-button>
    </div>
    <el-alert v-if="error" :title="error" type="error" :closable="false" />
    <template v-if="result">
      <div class="relationship-controls">
        <label>推導規則版本
          <el-select v-model="selectedRuleVersion" aria-label="推導規則版本" @change="load">
            <el-option v-for="version in ruleVersions" :key="version.id" :value="version.id"
              :label="version.label" />
          </el-select>
        </label>
        <label>資料版本
          <el-select v-model="selectedDataVersion" aria-label="資料版本" @change="load">
            <el-option v-for="version in dataVersions" :key="version" :value="version"
              :label="`${version.slice(0, 12)}${version === result.current_data_version ? '（最新）' : '（歷史）'}`" />
          </el-select>
        </label>
      </div>
      <div v-if="result.relationships.length" class="relationship-filters">
        <label>搜尋人物間關係
          <el-input v-model="searchQuery" clearable
            placeholder="姓名、關係類型、證據或識別碼" aria-label="搜尋人物間關係" />
        </label>
        <label>關係類型
          <el-select v-model="selectedTypeId" clearable placeholder="全部關係" aria-label="依關係類型篩選">
            <el-option v-for="type in relationshipTypes" :key="type.id" :value="type.id"
              :label="type.label" />
          </el-select>
        </label>
      </div>
      <details class="relationship-provenance">
        <summary>查看資料來源與生成狀態</summary>
        <p>資料集：<code>{{ result.dataset_id }}</code> · 使用資料版本：<code>{{ result.data_version }}</code></p>
        <p>使用推導規則版本：<code>{{ result.rule_version }}</code> · 資料記錄的原規則版本：{{ result.recorded_rule_version === 'unknown' ? '未知' : result.recorded_rule_version }}</p>
        <p role="note">共同參與不代表同期或實際互動。</p>
        <p v-if="result.recorded_rule_version === 'unknown'" role="note">此資料集沒有推導規則版本紀錄；上方顯示的是本次實際使用的規則版本。</p>
        <p v-if="statusText(result.generation_status?.friends) || statusText(result.generation_status?.blood)">
          <span v-if="statusText(result.generation_status?.friends)">好友{{ statusText(result.generation_status.friends) }}<template v-if="result.generation_status.friends === 'generated'">（{{ result.relationships.filter(r => r.type.id === 'http://purl.org/vocab/relationship/friendOf').length }} 組配對）</template></span>
          <span v-if="statusText(result.generation_status?.friends) && statusText(result.generation_status?.blood)">；</span>
          <span v-if="statusText(result.generation_status?.blood)">血緣{{ statusText(result.generation_status.blood) }}<template v-if="result.generation_status.blood === 'generated'">（{{ bloodPairCount }} 組配對）</template></span>。
        </p>
      </details>
      <el-empty v-if="!result.relationships.length" description="沒有可顯示的人物間關係" :image-size="65" />
      <p v-if="result.relationships.length" class="relationship-count">
        符合條件 {{ filteredRelationships.length }} / 共 {{ result.relationships.length }} 筆關係；每頁 {{ PAGE_SIZE }} 筆。
      </p>
      <el-empty v-if="result.relationships.length && !filteredRelationships.length"
        description="找不到符合條件的關係，請調整搜尋內容或篩選條件。" :image-size="65" />
      <div v-if="filteredRelationships.length" class="relationship-list">
        <article v-for="relation in pageRelationships" :key="`${relation.type.id}:${relation.people[0].id}:${relation.people[1].id}`" class="relationship-item">
          <h4>{{ relation.people[0].label }} {{ relation.direction === 'directed' ? '→' : '↔' }} {{ relation.people[1].label }}</h4>
          <p class="person-identities">識別資訊：<span v-for="(person, index) in relation.people" :key="person.id"><span v-if="index"> · </span>{{ person.label }}（<code>{{ shortId(person.id) }}</code>）</span></p>
          <p>{{ relation.type.label }} · {{ relation.category.label }}<template v-if="relation.supercategory"> · {{ relation.supercategory.label }}</template></p>
          <p v-if="relation.inferred_blood?.length">同一事實亦推導雙向血緣</p>
          <details><summary>人物 URI</summary><ul><li v-for="person in relation.people" :key="person.id">{{ person.label }}：{{ person.id }}</li></ul></details>
          <template v-if="relation.evidence.length">
            <p>{{ evidenceLabel(relation) }}：</p>
            <ul><li v-for="item in relation.evidence" :key="item.id"><strong>{{ item.label }}</strong> <small>{{ item.id }}</small></li></ul>
          </template>
        </article>
      </div>
      <el-pagination v-if="filteredRelationships.length > PAGE_SIZE" v-model:current-page="currentPage"
        :page-size="PAGE_SIZE" :total="filteredRelationships.length" layout="prev, pager, next, jumper, total"
        hide-on-single-page />
    </template>
  </section>
</template>

<style scoped>
.relationship-heading { display: flex; justify-content: space-between; align-items: start; gap: 1rem; flex-wrap: wrap; }
.relationship-heading h3 { margin: 0 0 .5rem; }
.relationship-heading p { margin: 0; }
.relationship-provenance { margin: .25rem 0 .75rem; color: var(--el-text-color-secondary); font-size: var(--text-sm); }
.relationship-provenance summary { width: fit-content; cursor: pointer; }
.relationship-provenance p { margin: .5rem 0; overflow-wrap: anywhere; }
.relationship-controls { display: flex; gap: 1rem; flex-wrap: wrap; margin: 1rem 0; }
.relationship-controls label { display: grid; gap: .35rem; min-width: min(100%, 20rem); }
.relationship-filters { display: grid; grid-template-columns: minmax(16rem, 2fr) minmax(12rem, 1fr); gap: 1rem; max-width: 52rem; margin: 1rem 0; }
.relationship-filters label { display: grid; gap: .35rem; min-width: 0; }
.relationship-list { display: grid; gap: 1rem; }
.relationship-count { color: var(--el-text-color-secondary); }
.relationship-item { padding: 1rem; border: 1px solid var(--el-border-color); border-radius: 8px; overflow-wrap: anywhere; }
.relationship-item h4, .relationship-item p { margin: 0 0 .5rem; }
.person-identities { color: var(--el-text-color-secondary); overflow-wrap: anywhere; }
.relationship-item ul { margin: .25rem 0 .75rem; padding-left: 1.5rem; }
.relationship-item details { margin-bottom: .5rem; }
.relationship-item summary { cursor: pointer; }
@media (max-width: 600px) { .relationship-filters { grid-template-columns: 1fr; } }
</style>
