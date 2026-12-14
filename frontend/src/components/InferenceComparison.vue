<script setup>
import { computed, ref } from 'vue'
import BinaryTable from './BinaryTable.vue'

const props = defineProps({ comparison: { type: Object, required: true } })
const stage = ref(props.comparison.stage_order.at(-1) || 'S1')
const tableKey = ref('people')
const stages = computed(() => props.comparison.stage_order)
const current = computed(() => props.comparison.stages[stage.value]?.tables[tableKey.value])
const stageIndex = computed(() => stages.value.indexOf(stage.value))
const previousStage = computed(() => stages.value[stageIndex.value - 1])
const previous = computed(() => previousStage.value
  ? props.comparison.stages[previousStage.value]?.tables[tableKey.value] : null)
const oneCount = computed(() => current.value?.values.flat().reduce((sum, value) => sum + value, 0) || 0)
const cellCount = computed(() => current.value?.values.flat().length || 0)
const delta = computed(() => {
  if (!previous.value || !current.value) return { gained: 0, lost: 0 }
  let gained = 0, lost = 0
  current.value.values.forEach((row, i) => row.forEach((value, j) => {
    const before = previous.value.values[i][j]
    if (value > before) gained++
    if (value < before) lost++
  }))
  return { gained, lost }
})
const relationCounts = computed(() => current.value?.columns.map((column, index) => ({
  column, count: current.value.values.reduce((sum, row) => sum + row[index], 0),
  gained: previous.value ? current.value.values.reduce((sum, row, i) =>
    sum + Number(row[index] > previous.value.values[i][index]), 0) : 0,
  lost: previous.value ? current.value.values.reduce((sum, row, i) =>
    sum + Number(row[index] < previous.value.values[i][index]), 0) : 0,
})) || [])
const displayTable = computed(() => {
  if (tableKey.value !== 'person_pairs' || !current.value) return current.value
  return { ...current.value, column_entities: current.value.column_entities.map(column => ({
    ...column, label: `${column.label} ${relationLabels[column.label]}`,
  })) }
})
const relationLabels = { R1: '共同修課', R2: '共同社團', R3: '朋友', R4: '生物親屬' }
const tableLabels = {
  people: ['人物形式脈絡', '人物', '欄位'],
  courses: ['課程形式脈絡', '課程', '欄位'],
  communities: ['社團形式脈絡', '社團', '欄位'],
  enrollment: ['選課關係脈絡', '人物', '課程'],
  teaching: ['授課關係脈絡', '人物', '課程'],
  membership: ['社團成員關係脈絡', '人物', '社團'],
  person_pairs: ['人物配對關係脈絡', '人物配對', '關係類型'],
}
const kinshipEvidence = computed(() => tableKey.value === 'person_pairs'
  ? (current.value?.row_entities || []).flatMap(pair => pair.kinship_evidence.map(fact => ({
    pair: pair.label, ...fact,
  }))) : [])
</script>

<template>
  <details class="inference-comparison">
    <summary>固定欄位脈絡比較 <span class="summary-meta">{{ stage }} · {{ tableLabels[tableKey][0] }}</span></summary>
    <section aria-label="固定欄位脈絡比較">
      <p>所有階段共用同一份人物、課程、社團與欄位清單；格值只讀取所選階段的 RDF。</p>
      <div class="comparison-controls">
        <el-select v-model="stage" aria-label="比較階段">
          <el-option v-for="item in stages" :key="item" :value="item" :label="item" />
        </el-select>
        <el-select v-model="tableKey" aria-label="比較脈絡">
          <el-option v-for="(labels, key) in tableLabels" :key="key" :value="key" :label="labels[0]" />
        </el-select>
      </div>
      <p role="status" class="comparison-counts">
        {{ stage }}：{{ oneCount }} 個 1 / {{ cellCount }} 格
        <template v-if="previousStage">；較 {{ previousStage }} 新增 {{ delta.gained }} 格、移除 {{ delta.lost }} 格</template>
        <template v-else>；基準階段</template>
      </p>
      <p v-if="tableKey === 'person_pairs'" class="relation-counts">
        <span v-for="item in relationCounts" :key="item.column">
          {{ item.column }} {{ relationLabels[item.column] }}：{{ item.count }} 組
          <template v-if="previousStage">（新增 {{ item.gained }}、移除 {{ item.lost }}）</template>
        </span>
      </p>
      <p v-if="previousStage" class="change-legend">綠色表示此階段新增的 1，紅色表示從 1 變為 0。</p>
      <BinaryTable v-if="displayTable" :table="displayTable" :title="tableLabels[tableKey][0]"
        :row-axis="tableLabels[tableKey][1]" :column-axis="tableLabels[tableKey][2]"
        :previous-table="previous"
        :relation="tableKey === 'enrollment' || tableKey === 'teaching' || tableKey === 'membership'" />
      <template v-if="tableKey === 'person_pairs'">
        <h5>R4 親屬關係方向證據</h5>
        <p v-if="!kinshipEvidence.length">此階段沒有具體親屬關係證據。</p>
        <el-table v-else :data="kinshipEvidence" aria-label="親屬方向證據">
          <el-table-column prop="pair" label="無序人物配對" min-width="180" />
          <el-table-column label="原始主體" min-width="240">
            <template #default="{ row }">{{ row.subject.label }} <code>{{ row.subject.uri }}</code></template>
          </el-table-column>
          <el-table-column prop="predicate" label="關係 URI" min-width="200" />
          <el-table-column label="原始客體" min-width="240">
            <template #default="{ row }">{{ row.object.label }} <code>{{ row.object.uri }}</code></template>
          </el-table-column>
        </el-table>
      </template>
    </section>
  </details>
</template>

<style scoped>
.inference-comparison { margin-block: 20px; }
.inference-comparison summary { cursor: pointer; font-weight: 600; width: fit-content; }
.summary-meta { color: var(--muted); font-size: var(--text-sm); font-weight: 400; }
.comparison-controls { display: flex; flex-wrap: wrap; gap: 10px; }
.comparison-controls .el-select { flex: 1 1 16rem; max-width: 28rem; }
.comparison-counts { font-weight: 600; }
.relation-counts { display: flex; flex-wrap: wrap; gap: 12px; }
.change-legend { color: #64748b; font-size: .9rem; }
</style>
