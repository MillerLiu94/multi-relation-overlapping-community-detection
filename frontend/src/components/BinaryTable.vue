<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  table: { type: Object, required: true }, title: { type: String, required: true },
  rowAxis: { type: String, required: true }, columnAxis: { type: String, required: true },
  relation: { type: Boolean, default: false },
  previousTable: { type: Object, default: null },
})
const emit = defineEmits(['select'])
const activeIndex = ref(-1)
const selectRow = row => { activeIndex.value = row.index; emit('select', row) }
const rowClass = ({ row }) => row.index === activeIndex.value ? 'row-selected' : ''
const reversed = ref(false)
const rowSearch = ref('')
const columnSearch = ref('')
const rows = computed(() => reversed.value ? props.table.column_entities : props.table.row_entities)
const columns = computed(() => reversed.value ? props.table.row_entities :
  (props.table.column_entities || props.table.columns.map(label => ({ label }))))
const matches = (item, query) => `${item.label} ${item.uri || ''}`.toLowerCase().includes(query.toLowerCase())
const indexedRows = computed(() => rows.value.map((item, index) => ({ ...item, index })))
const indexedColumns = computed(() => columns.value.map((item, index) => ({ ...item, index })))
const visibleRows = computed(() => indexedRows.value.filter(item => matches(item, rowSearch.value)))
const visibleColumns = computed(() => indexedColumns.value.filter(item => matches(item, columnSearch.value)))
const cell = (row, column) => reversed.value ? props.table.values[column][row] : props.table.values[row][column]
const changeClass = (row, column) => {
  if (!props.previousTable) return ''
  const before = reversed.value ? props.previousTable.values[column][row] :
    props.previousTable.values[row][column]
  const after = cell(row, column)
  return before === after ? '' : after ? 'cell-added' : 'cell-removed'
}
</script>

<template>
  <section class="table-panel">
    <div class="table-heading"><div><span class="eyebrow">{{ relation ? '關係脈絡 · 物件 × 物件' : '形式脈絡 · 物件 × 屬性' }}</span><h3>{{ title }}</h3><p class="matrix-axes">列：{{ reversed ? columnAxis : rowAxis }}　欄：{{ reversed ? rowAxis : columnAxis }}</p></div>
      <span class="matrix-size">{{ rows.length }} × {{ columns.length }}</span>
    </div>
    <div class="table-controls">
      <el-input v-model="rowSearch" aria-label="搜尋列" placeholder="搜尋列名稱或 URI" clearable />
      <el-input v-model="columnSearch" aria-label="搜尋欄" placeholder="搜尋欄名稱、URI 或屬性" clearable />
      <el-button v-if="relation" @click="reversed = !reversed">切換方向</el-button>
    </div>
    <div class="matrix-wrap">
      <el-table :data="visibleRows" border size="small" height="430" class="matrix-table"
        :row-class-name="rowClass" @row-click="selectRow">
        <el-table-column :label="reversed ? columnAxis : rowAxis" fixed="left" min-width="170">
          <template #default="scope"><EntityLabel :item="scope.row" /></template>
        </el-table-column>
        <el-table-column v-for="column in visibleColumns" :key="column.uri || column.label" min-width="120" align="center">
          <template #header><EntityLabel :item="column" /></template>
          <template #default="scope"><span :class="[cell(scope.row.index, column.index) ? 'cell-one' : 'cell-zero', changeClass(scope.row.index, column.index)]">{{ cell(scope.row.index, column.index) }}</span></template>
        </el-table-column>
      </el-table>
    </div>
  </section>
</template>

<script>
import EntityLabel from './EntityLabel.vue'
</script>

<style scoped>
.matrix-axes { margin: 4px 0 0; color: var(--muted); font-size: var(--text-sm); }
.table-controls { display: flex; gap: 12px; margin: 12px 0; }
.table-controls .el-input { max-width: 320px; }
.cell-added { color: #166534; background: #dcfce7; font-weight: 700; }
.cell-removed { color: #991b1b; background: #fee2e2; font-weight: 700; }
</style>
