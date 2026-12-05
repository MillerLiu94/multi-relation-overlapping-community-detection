<script setup>
import { ref } from 'vue'
import { Collection, Connection, CircleCheck, Grid, Clock } from '@element-plus/icons-vue'
import BinaryTable from './BinaryTable.vue'
import EntityBrowser from './EntityBrowser.vue'
import RelationshipGraph from './RelationshipGraph.vue'
import PersonRelationships from './PersonRelationships.vue'
import RelationshipAnalysis from './RelationshipAnalysis.vue'
import ValidationPanel from './ValidationPanel.vue'
import LatticePanel from './LatticePanel.vue'
import HistoryPanel from './HistoryPanel.vue'
import InferencePanel from './InferencePanel.vue'

defineProps({
  dataset: { type: Object, required: true },
  tables: { type: Object, required: true },
  graph: { type: Object, required: true },
})

const section = ref('data')
const dataTab = ref('entities')
const tableTab = ref('people')
const analysisTab = ref('person-relations')
const graphSelection = ref(null)
const entityNames = { person: '人物', course: '課程', community: '社團' }
const tableSettings = {
  people: { title: '人物形式脈絡', row: '人物', column: '屬性' },
  courses: { title: '課程形式脈絡', row: '課程', column: '屬性' },
  communities: { title: '社團形式脈絡', row: '社團', column: '屬性' },
  enrollment: { title: '選修關係', row: '人物', column: '課程', relation: true },
  teaching: { title: '教授關係', row: '人物', column: '課程', relation: true },
  membership: { title: '社團參與關係', row: '人物', column: '社團', relation: true },
}

function showTables() {
  section.value = 'data'
  dataTab.value = 'tables'
}
</script>

<template>
  <el-card class="panel browse-panel" shadow="never">
    <template #header>
      <div class="dataset-title">
        <div>
          <h1>資料集檢視</h1>
          <p>資料集 {{ dataset.id.slice(0, 8) }}</p>
        </div>
        <el-tag v-if="dataset.generator_version" type="info" effect="plain">
          生成器 {{ dataset.generator_version }}
        </el-tag>
      </div>
    </template>

    <el-tabs v-model="section" class="workbench-tabs">
      <el-tab-pane name="data">
        <template #label><el-icon aria-hidden="true"><Collection /></el-icon>資料瀏覽</template>
        <el-tabs v-model="dataTab" class="view-tabs">
          <el-tab-pane label="實體瀏覽" name="entities">
            <EntityBrowser :entities="dataset.entities" />
          </el-tab-pane>
          <el-tab-pane label="六張二元表" name="tables" lazy>
            <el-tabs v-model="tableTab" type="card">
              <el-tab-pane v-for="(settings, key) in tableSettings" :key="key"
                :label="settings.title" :name="key" lazy>
                <BinaryTable :table="tables[key]" :title="settings.title" :row-axis="settings.row"
                  :column-axis="settings.column" :relation="!!settings.relation" />
              </el-tab-pane>
            </el-tabs>
          </el-tab-pane>
        </el-tabs>
      </el-tab-pane>

      <el-tab-pane name="analysis" lazy>
        <template #label><el-icon aria-hidden="true"><Connection /></el-icon>關係分析</template>
        <el-tabs v-model="analysisTab" class="view-tabs">
          <el-tab-pane label="人物間關係" name="person-relations" lazy>
            <PersonRelationships :id="dataset.id"
              :active="section === 'analysis' && analysisTab === 'person-relations'" />
          </el-tab-pane>
          <el-tab-pane label="多重關係分析" name="relationship-analysis" lazy>
            <RelationshipAnalysis :id="dataset.id"
              :active="section === 'analysis' && analysisTab === 'relationship-analysis'" />
          </el-tab-pane>
          <el-tab-pane label="互動關係圖" name="graph" lazy>
            <div class="graph-legend">
              <span v-for="(name, key) in entityNames" :key="key"><i class="dot" :class="key" />{{ name }}</span>
              <span>點選節點可查看實體屬性</span>
            </div>
            <RelationshipGraph :data="graph" :entities="dataset.entities"
              :active="section === 'analysis' && analysisTab === 'graph'" @select="graphSelection = $event"
              @view-all="analysisTab = 'person-relations'" @view-tables="showTables" />
            <div v-if="graphSelection" class="graph-selection">
              <strong>{{ entityNames[graphSelection.type] }}｜{{ graphSelection.label }}</strong>
              <span v-for="(values, key) in graphSelection.properties" :key="key">{{ key }}：{{ values.join('、') }}</span>
            </div>
          </el-tab-pane>
        </el-tabs>
      </el-tab-pane>

      <el-tab-pane name="validation" lazy>
        <template #label><el-icon aria-hidden="true"><CircleCheck /></el-icon>資料檢查</template>
        <ValidationPanel :id="dataset.id" />
      </el-tab-pane>
      <el-tab-pane label="RDFS 推論" name="inference" lazy>
        <InferencePanel v-if="section === 'inference'" :id="dataset.id" />
      </el-tab-pane>
      <el-tab-pane name="lattice" lazy>
        <template #label><el-icon aria-hidden="true"><Grid /></el-icon>初始概念格</template>
        <LatticePanel :id="dataset.id" />
      </el-tab-pane>
      <el-tab-pane name="history" lazy>
        <template #label><el-icon aria-hidden="true"><Clock /></el-icon>版本歷史</template>
        <HistoryPanel v-if="section === 'history'" :id="dataset.id" />
      </el-tab-pane>
    </el-tabs>
  </el-card>
</template>

<style scoped>
.browse-panel { --el-card-padding: clamp(16px, 2.5vw, 32px); }
.dataset-title { display: flex; align-items: flex-start; justify-content: space-between; flex-wrap: wrap; gap: 10px; }
.dataset-title h1 { font-size: clamp(1.4rem, 2.8vw, 1.875rem); margin: 0; letter-spacing: -.02em; }
.dataset-title p { color: var(--muted); font-size: var(--text-sm); margin: 4px 0 0; }
.workbench-tabs :deep(> .el-tabs__header .el-tabs__item) { gap: 7px; padding-inline: clamp(10px, 1.6vw, 22px); }
.workbench-tabs :deep(> .el-tabs__header) { margin-bottom: 16px; }
.view-tabs :deep(> .el-tabs__header .el-tabs__item) { font-size: var(--text-sm); }
.view-tabs :deep(> .el-tabs__header) { margin-bottom: 24px; }
</style>
