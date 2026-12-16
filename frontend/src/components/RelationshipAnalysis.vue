<script setup>
import { computed, ref, watch } from 'vue'
import { errorMessage, readRelationshipAnalysis, readRelationshipWeights } from '../api'
import RelationshipWeights from './RelationshipWeights.vue'
import AnalysisRelationshipList from './AnalysisRelationshipList.vue'

const props = defineProps({ id: { type: String, required: true }, active: Boolean })
const result = ref(null)
const profiles = ref([])
const weightVersion = ref('')
const dataVersion = ref('')
const loading = ref(false)
const error = ref('')
const statusText = { complete: '涵蓋完整', not_generated: '尚未生成', unknown: '涵蓋狀態未知' }
let request = 0

const missingTypes = computed(() => result.value?.incomplete_types.map(type =>
  result.value.relation_types[type].label + '（' + statusText[result.value.coverage[type]] + '）'
).join('、'))

async function load() {
  const current = ++request
  loading.value = true
  error.value = ''
  try {
    const [analysis, catalog] = await Promise.all([
      readRelationshipAnalysis(props.id, dataVersion.value || undefined, weightVersion.value || undefined),
      profiles.value.length ? profiles.value : readRelationshipWeights(),
    ])
    if (current !== request) return
    profiles.value = catalog
    result.value = analysis
    weightVersion.value = analysis.weight_profile.id
  } catch (failure) {
    if (current !== request) return
    result.value = null
    error.value = errorMessage(failure)
  } finally {
    if (current === request) loading.value = false
  }
}

function selectWeight(id) {
  weightVersion.value = id
  load()
}

function weightSaved(profile) {
  if (!profiles.value.some(item => item.id === profile.id)) profiles.value.push(profile)
  if (weightVersion.value !== profile.id || !result.value) selectWeight(profile.id)
}

function refresh() {
  dataVersion.value = ''
  load()
}

function download() {
  const analysis = result.value
  const file = new Blob([JSON.stringify(analysis, null, 2)], { type: 'application/json' })
  const url = URL.createObjectURL(file)
  const link = document.createElement('a')
  link.href = url
  link.download = ['relationships', props.id.slice(0, 8), analysis.data_version.slice(0, 8),
    analysis.weight_profile.id.slice(11, 19)].join('-') + '.json'
  link.click()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}

watch(() => props.active, active => {
  if (active && !result.value && !loading.value) load()
}, { immediate: true })
</script>

<template>
  <section aria-label="多重關係分析" v-loading="loading" class="analysis stack gap-4">
    <div class="analysis-heading cluster cluster-between gap-3">
      <h3>分析設定</h3>
      <div class="analysis-actions cluster gap-2">
        <el-button text :disabled="loading" @click="refresh">重新讀取最新資料</el-button>
        <el-button text :disabled="loading || !result" @click="download">下載分析 JSON</el-button>
      </div>
    </div>
    <p class="section-description">依目前資料版本與關係權重，列出人物配對之間的各類分析關係、權重與支持證據。</p>
    <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon />
    <template v-if="result">
      <div class="analysis-settings">
        <div class="analysis-version field">
          <span class="field-label">資料版本</span>
          <el-select v-model="dataVersion" aria-label="資料版本" :disabled="loading"
            :empty-values="[null, undefined]" @change="load">
            <el-option value="" :label="`最新資料（${result.current_data_version.slice(0, 12)}）`" />
            <el-option v-for="version in result.available_data_versions" :key="version" :value="version"
              :label="version.slice(0, 12) + (version === result.current_data_version ? '（目前版本）' : '')" />
          </el-select>
        </div>
        <RelationshipWeights :profiles="profiles" :profile="result.weight_profile"
          :types="result.relation_types" :coverage="result.coverage"
          :absence="result.absence_interpretation" :disabled="loading"
          @select="selectWeight" @saved="weightSaved" />
      </div>
      <details class="analysis-provenance">
        <summary>本次分析版本</summary>
        <dl>
          <dt>資料集</dt><dd><code>{{ result.dataset_id }}</code></dd>
          <dt>資料版本</dt><dd><code>{{ result.data_version }}</code></dd>
          <dt>推導規則</dt><dd><code>{{ result.rule_version }}</code></dd>
          <dt>Schema</dt><dd><code>{{ result.schema_version }}</code></dd>
          <dt>分析策略</dt><dd><code>{{ result.strategy_version }}</code></dd>
          <dt>權重版本</dt><dd><code>{{ result.weight_profile.id }}</code></dd>
        </dl>
      </details>
      <el-alert v-if="missingTypes" title="分析未完整" type="warning" :closable="false" show-icon
        :description="missingTypes + ' 的未列配對保留未知。以下仍列出有證據的關係。'" />
      <el-alert v-if="result.issues.length" :title="'分析未完整 · 已排除 ' + result.issues.length + ' 項無效事實'"
        type="warning" :closable="false" show-icon />
      <details v-if="result.issues.length" class="analysis-provenance">
        <summary>查看被排除的事實</summary>
        <ul>
          <li v-for="issue in result.issues.slice(0, 20)" :key="JSON.stringify(issue)">
            {{ issue.message }} <code>{{ issue.subject }} · {{ issue.predicate }} · {{ issue.object }}</code>
          </li>
        </ul>
        <p v-if="result.issues.length > 20">完整清單可在下載的 JSON 查看。</p>
      </details>
      <AnalysisRelationshipList :result="result" />
    </template>
  </section>
</template>

<style scoped>
.analysis { min-height: 12rem; }
.analysis-heading h3 { margin: 0; }
.analysis-actions .el-button + .el-button { margin-left: 0; }
.analysis-settings { display: grid; grid-template-columns: minmax(0, 18rem) minmax(0, 1fr); column-gap: 1.25rem; row-gap: .5rem; align-items: start; }
.analysis-version { grid-column: 1; grid-row: 1; width: 100%; max-width: 18rem; font-size: var(--text-sm); }
.analysis-version .field-label { font-weight: 600; }
.analysis-settings :deep(.weight-section) { display: contents; }
.analysis-settings :deep(.weight-controls) { grid-column: 2; grid-row: 1; }
.analysis-settings :deep(.types-panel) { grid-column: 1 / -1; grid-row: 2; justify-self: start; }
.analysis-provenance { color: var(--muted); font-size: var(--text-sm); overflow-wrap: anywhere; }
.analysis-provenance summary { cursor: pointer; width: fit-content; }
.analysis-provenance dl { display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: .3rem .75rem; }
.analysis-provenance dd { margin: 0; }
@media (max-width: 760px) {
  .analysis-settings { grid-template-columns: 1fr; }
  .analysis-version,
  .analysis-settings :deep(.weight-controls),
  .analysis-settings :deep(.types-panel) { grid-column: 1; grid-row: auto; }
}
@media (max-width: 620px) {
  .analysis-version { max-width: none; }
}
</style>
