<script setup>
import { ref } from 'vue'
import { Collection, Connection, CircleCheck, Clock } from '@element-plus/icons-vue'
import DataPanel from './DataPanel.vue'
import AnalysisPanel from './AnalysisPanel.vue'
import { ValidationPanel } from '../../features/validation/index.js'
import { InferencePanel } from '../../features/inference/index.js'
import { HistoryPanel } from '../../features/history/index.js'

defineProps({
  dataset: { type: Object, required: true },
  tables: { type: Object, required: true },
  graph: { type: Object, required: true },
})

const section = ref('data')
const dataTab = ref('entities')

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
        <DataPanel v-model:tab="dataTab" :entities="dataset.entities" :tables="tables" />
      </el-tab-pane>

      <el-tab-pane name="analysis" lazy>
        <template #label><el-icon aria-hidden="true"><Connection /></el-icon>關係分析</template>
        <AnalysisPanel :dataset="dataset" :graph="graph" :active="section === 'analysis'"
          @view-tables="showTables" />
      </el-tab-pane>

      <el-tab-pane name="validation" lazy>
        <template #label><el-icon aria-hidden="true"><CircleCheck /></el-icon>資料檢查</template>
        <ValidationPanel :id="dataset.id" />
      </el-tab-pane>
      <el-tab-pane label="RDFS 推論" name="inference" lazy>
        <InferencePanel v-if="section === 'inference'" :id="dataset.id" />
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
</style>
