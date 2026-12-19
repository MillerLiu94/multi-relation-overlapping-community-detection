<script setup>
import { computed, ref, watch } from 'vue'
import { inferenceSourceLabels as sources } from '../inferenceLabels'
import { predicateInfo, termInfo } from '../inferenceTermLabels'

const props = defineProps({
  rows: { type: Array, required: true },
  stage: { type: String, required: true },
  view: { type: String, required: true },
  entities: { type: Array, default: () => [] },
  vocabulary: { type: Object, default: () => ({}) },
})
const emit = defineEmits(['update:view'])

const entityFilter = ref('')
const predicateFilter = ref('')
const sourceFilter = ref('')
const displayMode = ref('new')
const showRawUri = ref(false)
const page = ref(1)
const pageSize = 25
const scope = computed({ get: () => props.view, set: value => emit('update:view', value) })
const newSources = computed(() => props.stage === 'S1' ? ['standard-rdfs']
  : props.stage === 'S2' ? ['custom-rules', 'post-rules-rdfs'] : [])
const onlyNew = computed(() => props.stage !== 'S0' && displayMode.value === 'new')
const baseRows = computed(() => onlyNew.value
  ? props.rows.filter(row => newSources.value.includes(row.source)) : props.rows)
const matchingRows = computed(() => {
  const entity = entityFilter.value.trim().toLocaleLowerCase()
  const predicate = predicateFilter.value.trim().toLocaleLowerCase()
  return baseRows.value.filter(row => {
    const [subject, property, object] = row.triple.map(term => term.toLocaleLowerCase())
    return (!entity || subject.includes(entity) || object.includes(entity)) &&
      (!predicate || property.includes(predicate)) &&
      (!sourceFilter.value || row.source === sourceFilter.value)
  })
})
const visibleRows = computed(() => matchingRows.value.slice((page.value - 1) * pageSize, page.value * pageSize))
const pageStart = computed(() => matchingRows.value.length ? (page.value - 1) * pageSize + 1 : 0)
const pageEnd = computed(() => Math.min(page.value * pageSize, matchingRows.value.length))
const hasFilters = computed(() => Boolean(entityFilter.value || predicateFilter.value || sourceFilter.value))
const sourceCounts = computed(() => {
  const counts = {}
  for (const row of baseRows.value) counts[row.source] = (counts[row.source] || 0) + 1
  return counts
})
const sourceOptions = computed(() => Object.entries(sources)
  .filter(([source]) => sourceCounts.value[source])
  .map(([source, label]) => ({ source, label, count: sourceCounts.value[source] })))
const entityMap = computed(() => new Map(props.entities.map(entity => [entity.id, entity])))
const subjectInfo = term => termInfo(term, entityMap.value)
const predicate = term => predicateInfo(term, props.vocabulary)
const predicateParts = term => predicate(term).label
  .split(/(?<=[:.])(?![:.])|(?<=[a-z0-9])(?=[A-Z])/)
  .filter(Boolean)

function clearFilters() {
  entityFilter.value = ''
  predicateFilter.value = ''
  sourceFilter.value = ''
}
watch([() => props.stage, () => props.view, displayMode, entityFilter, predicateFilter, sourceFilter],
  () => { page.value = 1 })
watch([() => props.stage, () => props.view, displayMode], () => {
  if (sourceFilter.value && !sourceOptions.value.some(option => option.source === sourceFilter.value)) {
    sourceFilter.value = ''
  }
})
</script>

<template>
  <section class="facts-table stack gap-3" aria-label="三元組清單">
    <div class="table-toolbar stack gap-2">
      <div class="table-scope cluster">
        <span class="control-label">表格範圍</span>
        <el-radio-group v-model="scope" aria-label="表格範圍">
          <el-radio-button value="domain">領域事實</el-radio-button>
          <el-radio-button value="closure">完整閉包</el-radio-button>
        </el-radio-group>
      </div>
      <div class="filters">
        <label class="filter-field field">
          <span class="field-label">實體</span>
          <el-input v-model="entityFilter" aria-label="實體 URI" placeholder="例如 person/0001" clearable />
        </label>
        <label class="filter-field field">
          <span class="field-label">RDF 屬性</span>
          <el-input v-model="predicateFilter" aria-label="RDF 屬性" placeholder="例如 rdf:type" clearable />
        </label>
        <label class="filter-field field">
          <span class="field-label">來源</span>
          <el-select v-model="sourceFilter" aria-label="來源" placeholder="所有來源" clearable>
            <el-option v-for="option in sourceOptions" :key="option.source" :value="option.source"
              :label="`${option.label}（${option.count}）`" />
          </el-select>
        </label>
        <label v-if="stage !== 'S0'" class="filter-field field display-mode">
          <span class="field-label">顯示</span>
          <el-select v-model="displayMode" aria-label="顯示">
            <el-option value="new" label="只看新增" />
            <el-option value="all" label="顯示全部" />
          </el-select>
        </label>
        <el-checkbox v-model="showRawUri" class="uri-toggle">顯示完整 URI</el-checkbox>
      </div>
      <div class="count-line cluster">
        <p class="result-count" aria-live="polite">
          符合 {{ matchingRows.length }} 筆<span v-if="matchingRows.length"> · 第 {{ pageStart }}–{{ pageEnd }} 筆</span>
        </p>
        <el-button v-if="hasFilters" text @click="clearFilters">清除篩選</el-button>
      </div>
    </div>
    <p v-if="!matchingRows.length" class="empty">沒有符合的三元組</p>
    <p v-else class="scroll-hint">表格可左右滑動查看完整欄位</p>
    <el-table :data="visibleRows" aria-label="推論三元組">
      <el-table-column label="主詞" min-width="160">
        <template #default="{ row }">
          <code v-if="showRawUri">{{ row.triple[0] }}</code>
          <span v-else class="term-label" :title="subjectInfo(row.triple[0]).title">
            {{ subjectInfo(row.triple[0]).label }}
          </span>
        </template>
      </el-table-column>
      <el-table-column label="述詞" min-width="160">
        <template #default="{ row }">
          <code v-if="showRawUri">{{ row.triple[1] }}</code>
          <code v-else class="term-predicate" :title="predicate(row.triple[1]).title"><template v-for="(part, partIndex) in predicateParts(row.triple[1])" :key="partIndex"><wbr v-if="partIndex" />{{ part }}</template></code>
        </template>
      </el-table-column>
      <el-table-column label="受詞" min-width="160">
        <template #default="{ row }">
          <code v-if="showRawUri">{{ row.triple[2] }}</code>
          <span v-else class="term-label" :title="subjectInfo(row.triple[2]).title">
            {{ subjectInfo(row.triple[2]).label }}
          </span>
        </template>
      </el-table-column>
      <el-table-column label="來源" width="125">
        <template #default="{ row }">
          <span class="source-label">{{ sources[row.source] }}</span>
        </template>
      </el-table-column>
    </el-table>
    <el-pagination v-if="matchingRows.length > pageSize" v-model:current-page="page"
      :page-size="pageSize" :total="matchingRows.length" layout="prev, pager, next" :pager-count="5" />
  </section>
</template>

<style scoped>
.table-toolbar { margin-block: 0; }
.control-label { color: var(--muted); font-size: var(--text-sm); font-weight: 600; }
.filter-field { font-weight: 600; }
.filter-field.display-mode { max-width: 10rem; }
.uri-toggle { margin-bottom: 2px; }
.result-count { margin: 0; color: var(--muted); font-size: var(--text-sm); }
.empty { margin: 0; }
.scroll-hint { display: none; margin: 0; color: var(--muted); font-size: var(--text-sm); }
@media (max-width: 620px) {
  .scroll-hint { display: block; }
}
.term-label { font-size: var(--text-sm); }
.term-predicate { font-size: var(--text-sm); }
.source-label { display: inline-block; padding: 1px 6px; border-radius: var(--radius-xs); background: var(--surface-soft); color: var(--ink); font-size: var(--text-xs); font-weight: 600; }
</style>
