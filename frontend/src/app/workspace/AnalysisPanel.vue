<script setup>
import { ref } from 'vue'
import { PersonRelationships } from '../../features/person-relationships/index.js'
import { RelationshipAnalysis } from '../../features/relationship-analysis/index.js'
import { RelationshipGraph } from '../../features/graph/index.js'
import { entityTypeLabels } from '../../shared/domain/entityTypes.js'

defineProps({
  dataset: { type: Object, required: true },
  graph: { type: Object, required: true },
  active: Boolean,
})
defineEmits(['view-tables'])

const analysisTab = ref('person-relations')
const graphSelection = ref(null)
</script>

<template>
  <el-tabs v-model="analysisTab" class="view-tabs">
    <el-tab-pane label="人物間關係" name="person-relations" lazy>
      <PersonRelationships :id="dataset.id" :active="active && analysisTab === 'person-relations'" />
    </el-tab-pane>
    <el-tab-pane label="多重關係分析" name="relationship-analysis" lazy>
      <RelationshipAnalysis :id="dataset.id"
        :active="active && analysisTab === 'relationship-analysis'" />
    </el-tab-pane>
    <el-tab-pane label="互動關係圖" name="graph" lazy>
      <div class="graph-legend">
        <span v-for="(name, key) in entityTypeLabels" :key="key"><i class="dot" :class="key" />{{ name }}</span>
        <span>點選節點可查看實體屬性</span>
      </div>
      <RelationshipGraph :data="graph" :entities="dataset.entities"
        :active="active && analysisTab === 'graph'" @select="graphSelection = $event"
        @view-all="analysisTab = 'person-relations'" @view-tables="$emit('view-tables')" />
      <div v-if="graphSelection" class="graph-selection">
        <strong>{{ entityTypeLabels[graphSelection.type] }}｜{{ graphSelection.label }}</strong>
        <span v-for="(values, key) in graphSelection.properties" :key="key">{{ key }}：{{ values.join('、') }}</span>
      </div>
    </el-tab-pane>
  </el-tabs>
</template>

<style scoped>
.view-tabs :deep(> .el-tabs__header .el-tabs__item) { font-size: var(--text-sm); }
.view-tabs :deep(> .el-tabs__header) { margin-bottom: 24px; }
.graph-legend { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 20px; padding-block: 8px 16px; color: var(--muted); font-size: var(--text-sm); }
.graph-legend span:last-child { margin-inline-start: auto; }
.dot { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 6px; }
.dot.person { background: var(--person); }
.dot.course { background: var(--course); }
.dot.community { background: var(--community); }
.graph-selection { display: flex; flex-wrap: wrap; gap: 12px; padding: 12px; margin-top: 10px; background: var(--accent-soft); border-radius: 8px; font-size: var(--text-sm); }
.graph-selection strong { width: 100%; }
.graph-selection span { color: var(--muted); }
@media (max-width: 600px) { .graph-legend span:last-child { width: 100%; margin-inline-start: 0; } }
</style>
