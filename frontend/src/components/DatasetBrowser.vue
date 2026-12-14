<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { Clock, Close, Collection, Connection, Cpu, DocumentChecked, Grid, Share } from '@element-plus/icons-vue'
import BinaryTable from './BinaryTable.vue'
import EntityBrowser from './EntityBrowser.vue'
import RelationshipGraph from './RelationshipGraph.vue'
import PersonRelationships from './PersonRelationships.vue'
import RelationshipAnalysis from './RelationshipAnalysis.vue'
import ValidationPanel from './ValidationPanel.vue'
import LatticePanel from './LatticePanel.vue'
import HistoryPanel from './HistoryPanel.vue'
import InferencePanel from './InferencePanel.vue'
import WorkbenchRail from './WorkbenchRail.vue'
import DatasetInspector from './DatasetInspector.vue'
import ConceptLatticeIcon from './ConceptLatticeIcon.vue'
import InteractionGraphIcon from './InteractionGraphIcon.vue'
import './workbench.css'

const props = defineProps({
  dataset: { type: Object, required: true },
  tables: { type: Object, required: true },
  graph: { type: Object, required: true },
})

const section = ref('entities')
const tableTab = ref('people')
const graphSelection = ref(null)
const tableSelection = ref(null)
const inspectorOpen = ref(false)
const inspectorSections = ['tables', 'graph']
const GUIDE_KEY = 'national-science:flow-guide-dismissed'
function readGuideDismissed() {
  try { return localStorage.getItem(GUIDE_KEY) === '1' } catch { return false }
}
const guideOpen = ref(!readGuideDismissed())
function dismissGuide() {
  guideOpen.value = false
  try { localStorage.setItem(GUIDE_KEY, '1') } catch { /* 無法保存時只在本次隱藏 */ }
}
const wide = ref(window.matchMedia('(min-width: 1101px)').matches)
const media = window.matchMedia('(min-width: 1101px)')
const syncWide = event => { wide.value = event.matches }
onMounted(() => media.addEventListener('change', syncWide))
onBeforeUnmount(() => media.removeEventListener('change', syncWide))

const sections = [
  { key: 'entities', label: '實體瀏覽', short: '實體', icon: Collection, group: '檢視' },
  { key: 'tables', label: '六張二元表', short: '二元表', icon: Grid },
  { key: 'person-relations', label: '人物間關係', short: '人物關係', icon: Connection },
  { key: 'relationship-analysis', label: '多重關係分析', short: '多重關係', icon: Share },
  { key: 'graph', label: '互動關係圖', short: '互動圖', icon: InteractionGraphIcon },
  { key: 'validation', label: '資料檢查', short: '檢查', icon: DocumentChecked, group: '分析' },
  { key: 'inference', label: 'RDFS 推論', short: '推論', icon: Cpu },
  { key: 'lattice', label: '初始概念格', short: '概念格', icon: ConceptLatticeIcon },
  { key: 'history', label: '版本歷史', short: '歷史', icon: Clock, group: '紀錄' },
]
const tableSettings = {
  people: { title: '人物形式脈絡', row: '人物', column: '屬性', rowType: 'person' },
  courses: { title: '課程形式脈絡', row: '課程', column: '屬性', rowType: 'course' },
  communities: { title: '社團形式脈絡', row: '社團', column: '屬性', rowType: 'community' },
  enrollment: { title: '選修關係', row: '人物', column: '課程', relation: true, rowType: 'person' },
  teaching: { title: '教授關係', row: '人物', column: '課程', relation: true, rowType: 'person' },
  membership: { title: '社團參與關係', row: '人物', column: '社團', relation: true, rowType: 'person' },
}
const counts = computed(() => {
  const totals = { person: 0, course: 0, community: 0 }
  for (const entity of props.dataset.entities) totals[entity.type] += 1
  return totals
})
const roleCounts = computed(() => {
  const config = props.dataset.config || {}
  let students = Number(config.students) || 0
  let teachers = Number(config.teachers) || 0
  if (!students && !teachers) {
    for (const entity of props.dataset.entities) {
      if (entity.type !== 'person') continue
      const identity = [].concat(entity.properties?.['身分'] || [])
      if (identity.includes('Student')) students += 1
      if (identity.includes('Teacher')) teachers += 1
    }
  }
  const overlap = Number(config.overlapping_people)
  return { students, teachers, overlap: Number.isFinite(overlap) ? overlap : Math.max(0, students + teachers - counts.value.person) }
})
const roleText = computed(() => {
  const { students, teachers, overlap } = roleCounts.value
  return `${students} 學生、${teachers} 教師${overlap ? `，${overlap} 人重疊` : ''}`
})
const showInspector = computed(() => wide.value && inspectorOpen.value
  && inspectorSections.includes(section.value))
const selection = computed(() => {
  if (section.value === 'graph') return graphSelection.value
  if (section.value === 'tables') return tableSelection.value
  return null
})

function selectTableRow(row) {
  const settings = tableSettings[tableTab.value]
  const entity = props.dataset.entities.find(item => item.label === row.label)
  tableSelection.value = entity || { label: row.label, type: settings.rowType, properties: {} }
  inspectorOpen.value = true
}
function selectGraphEntity(entity) {
  graphSelection.value = entity
  if (entity) inspectorOpen.value = true
}
function openTables() {
  tableTab.value = 'people'
  section.value = 'tables'
}
watch(section, () => { inspectorOpen.value = false })
</script>

<template>
  <div class="workbench">
    <header class="dataset-bar">
      <div class="dataset-identity">
        <span class="eyebrow">Research dataset</span>
        <div class="identity-line">
          <h1>合成資料集 <span class="dataset-hash">#{{ dataset.id.slice(0, 4) }}</span></h1>
          <span class="dataset-code">資料集 {{ dataset.id.slice(0, 8) }}</span>
        </div>
        <p class="dataset-meta">
          生成器 {{ dataset.generator_version || '未記錄' }} · seed {{ dataset.config?.seed ?? '—' }} · {{ counts.person }} 人物（{{ roleText }}）
        </p>
      </div>
      <div class="dataset-bar-side">
        <div class="dataset-chips" aria-label="資料集規模">
          <span :title="roleText"><b>{{ counts.person }}</b>人物</span>
          <span><b>{{ counts.course }}</b>課程</span>
          <span><b>{{ counts.community }}</b>社團</span>
          <span><b>{{ graph.edges.length }}</b>關係</span>
        </div>
        <button type="button" class="inspector-toggle" v-if="inspectorSections.includes(section)"
          :aria-expanded="showInspector" @click="inspectorOpen = !inspectorOpen">
          {{ showInspector ? '收合檢視器' : '開啟檢視器' }}
        </button>
      </div>
    </header>

    <div v-if="guideOpen" class="flow-guide" role="note">
      <span class="flow-guide-label">建議流程</span>
      <span class="flow-guide-steps">
        <span>檢視資料</span>
        <span class="flow-guide-arrow" aria-hidden="true">→</span>
        <span>資料檢查</span>
        <span class="flow-guide-arrow" aria-hidden="true">→</span>
        <span>推論或概念格</span>
      </span>
      <button type="button" class="flow-guide-close" aria-label="關閉建議流程" @click="dismissGuide">
        <el-icon aria-hidden="true"><Close /></el-icon>
      </button>
    </div>

    <div class="workbench-body">
      <WorkbenchRail :sections="sections" :active="section" @select="section = $event" />

      <main class="workbench-main">
        <EntityBrowser v-if="section === 'entities'" :entities="dataset.entities" />

        <section v-else-if="section === 'tables'" aria-label="六張二元表">
          <el-tabs v-model="tableTab" type="card" class="table-tabs">
            <el-tab-pane v-for="(settings, key) in tableSettings" :key="key"
              :label="settings.title" :name="key" lazy>
              <BinaryTable :table="tables[key]" :title="settings.title" :row-axis="settings.row"
                :column-axis="settings.column" :relation="!!settings.relation" @select="selectTableRow" />
            </el-tab-pane>
          </el-tabs>
        </section>

        <PersonRelationships v-else-if="section === 'person-relations'" :id="dataset.id" active />
        <RelationshipAnalysis v-else-if="section === 'relationship-analysis'" :id="dataset.id" active />

        <section v-else-if="section === 'graph'" aria-label="互動關係圖">
          <RelationshipGraph :data="graph" :entities="dataset.entities" :active="true"
            @select="selectGraphEntity" @view-all="section = 'person-relations'" @view-tables="openTables" />
        </section>

        <ValidationPanel v-else-if="section === 'validation'" :id="dataset.id" />
        <InferencePanel v-else-if="section === 'inference'" :id="dataset.id" :entities="dataset.entities" />
        <LatticePanel v-else-if="section === 'lattice'" :id="dataset.id" :entities="dataset.entities" @navigate="section = $event" />
        <HistoryPanel v-else-if="section === 'history'" :id="dataset.id" />
      </main>

      <DatasetInspector v-if="showInspector" :dataset="dataset" :selection="selection"
        :counts="counts" :relation-count="graph.edges.length" @close="inspectorOpen = false" />
    </div>
  </div>
</template>
