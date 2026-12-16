<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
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
import FlowProgress from './FlowProgress.vue'
import { sections, tableSettings } from '../workbenchSections.js'
import { useResearchFlow } from '../useResearchFlow.js'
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
const flow = useResearchFlow(props.dataset.id)
const wide = ref(window.matchMedia('(min-width: 1101px)').matches)
const media = window.matchMedia('(min-width: 1101px)')
const syncWide = event => { wide.value = event.matches }
onMounted(() => {
  media.addEventListener('change', syncWide)
  flow.refresh()
})
onBeforeUnmount(() => media.removeEventListener('change', syncWide))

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
watch(section, () => {
  inspectorOpen.value = false
  flow.refresh()
})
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

    <FlowProgress :active-section="section" :states="flow.statuses" @navigate="section = $event" />

    <div class="workbench-body">
      <WorkbenchRail :sections="sections" :active="section" :statuses="flow.statuses"
        @select="section = $event" />

      <main class="workbench-main">
        <EntityBrowser v-if="section === 'entities'" :entities="dataset.entities" />

        <section v-else-if="section === 'tables'" aria-label="六張二元表">
          <p class="section-description view-purpose">以六張二元表查看三張形式脈絡與三張關係脈絡，確認物件與屬性或關係的對應。</p>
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

        <ValidationPanel v-else-if="section === 'validation'" :id="dataset.id"
          @changed="flow.refresh" @navigate="section = $event" />
        <InferencePanel v-else-if="section === 'inference'" :id="dataset.id" :entities="dataset.entities"
          @changed="flow.refresh" />
        <LatticePanel v-else-if="section === 'lattice'" :id="dataset.id" :entities="dataset.entities"
          @changed="flow.refresh" @navigate="section = $event" />
        <HistoryPanel v-else-if="section === 'history'" :id="dataset.id" />
      </main>

      <DatasetInspector v-if="showInspector" :dataset="dataset" :selection="selection"
        :counts="counts" :relation-count="graph.edges.length" @close="inspectorOpen = false" />
    </div>
  </div>
</template>
