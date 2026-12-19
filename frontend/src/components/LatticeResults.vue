<script setup>
import { computed, ref, watch } from 'vue'
import { ArrowDown, ArrowUp } from '@element-plus/icons-vue'
import LatticeGraph from './LatticeGraph.vue'
import GraphNavigation from './GraphNavigation.vue'
import { attributeLabel, conceptSummary, createEntityLabels } from '../latticeLabels'
const props = defineProps({
  result: { type: Object, required: true },
  entities: { type: Array, default: () => [] },
})
const names = { people: '人物', courses: '課程', communities: '社團' }
const tab = ref('people'), query = ref(''), loaded = ref({}), limit = ref(50)
const selected = ref(null), graph = ref(null), expanded = ref(false)
const concepts = computed(() => props.result.lattices[tab.value].concepts)
const selectedConcept = computed(() => concepts.value.find(c => c.id === selected.value))
const labelOf = computed(() => createEntityLabels(props.entities))
const objectNames = concept => concept.objects.map(labelOf.value)
const summaryOf = concept => conceptSummary(concept, labelOf.value)
const graphHeight = computed(() => expanded.value ? 640 : 400)
const matches = computed(() => {
  const text = query.value.trim().toLocaleLowerCase()
  return text ? concepts.value.filter(concept => [
    String(concept.id), ...concept.objects, ...objectNames(concept), ...concept.attributes,
  ].some(value => String(value).toLocaleLowerCase().includes(text))) : concepts.value
})
const visible = computed(() => matches.value.slice(0, limit.value))
function loadMore(event) {
  const list = event.currentTarget
  if (list.scrollTop + list.clientHeight >= list.scrollHeight - 100) limit.value += 50
}
function select(id) { selected.value = id; graph.value?.focus(id) }
watch([tab, query, () => props.result], () => { limit.value = 50 })
watch([tab, () => props.result], () => { selected.value = null })
watch(() => props.result, () => { loaded.value = {}; expanded.value = false })
</script>
<template>
  <el-tabs v-model="tab">
    <el-tab-pane v-for="(name, key) in names" :key="key" :label="name" :name="key" />
  </el-tabs>
  <div class="lattice-query">
    <el-input v-model="query" aria-label="搜尋概念" placeholder="搜尋概念編號、姓名、ID 或屬性" clearable />
    <p>符合 {{ matches.length }} 個概念</p>
    <p v-if="query && !matches.length" class="lattice-search-hint">可搜尋姓名、物件 ID、URI 或屬性關鍵字。</p>
  </div>
  <div v-if="concepts.length > 256 && !loaded[tab]">
    <p>此圖有 {{ concepts.length }} 個節點，載入可能影響瀏覽器效能。</p>
    <el-button @click="loaded[tab] = true">載入完整圖</el-button>
  </div>
  <template v-else>
    <section class="lattice-graph-panel" aria-label="概念格圖表">
      <div class="lattice-graph-toolbar">
        <div class="lattice-graph-count">
          <span>圖中 <strong>{{ concepts.length }}</strong> 個概念</span>
        </div>
        <div class="lattice-graph-actions">
          <GraphNavigation class="lattice-graph-navigation" show-fit @zoom="graph?.zoom($event)" @fit="graph?.fit()" />
          <span class="lattice-graph-divider" aria-hidden="true" />
          <el-button class="lattice-expand-button" :icon="expanded ? ArrowDown : ArrowUp" @click="expanded = !expanded">
            {{ expanded ? '收合圖表' : '展開圖表' }}
          </el-button>
        </div>
      </div>
      <LatticeGraph ref="graph" :key="`${result.id}-${tab}`" :concepts="concepts" :entities="entities"
        :height="graphHeight" @select="selected = $event" />
    </section>
  </template>
  <section v-if="selectedConcept" class="lattice-selected" aria-label="選取的概念">
    <h3>概念 {{ selectedConcept.id }}</h3>
    <p>物件：{{ objectNames(selectedConcept).join('、') || '空集合' }}
      <span class="lattice-count">（{{ selectedConcept.objects.length }} 個）</span></p>
    <p>共同屬性：{{ selectedConcept.attributes.map(attributeLabel).join('、') || '空集合' }}</p>
    <details v-if="selectedConcept.objects.length" class="lattice-uri-details">
      <summary>顯示物件 URI</summary>
      <ul><li v-for="uri in selectedConcept.objects" :key="uri"><code>{{ uri }}</code></li></ul>
    </details>
  </section>
  <div :key="`${tab}-${query}`" class="lattice-concept-list" role="region" aria-label="概念清單" tabindex="0" @scroll="loadMore">
    <el-collapse>
      <el-collapse-item v-for="concept in visible" :key="concept.id" :name="concept.id">
        <template #title>
          <span class="lattice-concept-title">
            <strong>概念 {{ concept.id }}</strong>
            <span class="lattice-concept-summary">{{ summaryOf(concept) }}</span>
          </span>
        </template>
        <p>物件：{{ objectNames(concept).join('、') || '空集合' }}
          <span class="lattice-count">（{{ concept.objects.length }} 個）</span></p>
        <p>共同屬性：{{ concept.attributes.map(attributeLabel).join('、') || '空集合' }}</p>
        <p>直接上方：{{ concept.upper.join('、') || '無' }}；直接下方：{{ concept.lower.join('、') || '無' }}</p>
        <el-button v-if="graph" @click.stop="select(concept.id)">在圖中定位</el-button>
      </el-collapse-item>
    </el-collapse>
  </div>
</template>

<style scoped>
.lattice-query { display: grid; gap: 4px; margin-block: 12px 16px; }
.lattice-query p { margin: 0; color: var(--muted); font-size: var(--text-sm); }
.lattice-search-hint { color: var(--accent) !important; }
.lattice-graph-panel {
  overflow: hidden;
  margin-block: 12px 20px;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--surface);
}
.lattice-graph-toolbar {
  display: flex;
  min-height: 64px;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 16px;
  border-bottom: 1px solid var(--line);
  background: linear-gradient(105deg, var(--surface), #f7f9fb);
}
.lattice-graph-actions { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.lattice-graph-count { display: inline-flex; align-items: center; color: var(--muted); font-size: var(--text-sm); }
.lattice-graph-count strong { color: var(--ink); font-size: 1rem; }
.lattice-graph-divider { width: 1px; height: 24px; background: var(--line); }
.lattice-concept-title { display: flex; flex-wrap: wrap; align-items: baseline; gap: 2px 10px; min-width: 0; }
.lattice-concept-title strong { font-weight: 600; }
.lattice-concept-summary { color: var(--muted); font-size: var(--text-xs); overflow-wrap: anywhere; }
:deep(.el-collapse-item__header) { height: auto; min-height: 48px; padding-block: 9px; line-height: 1.5; }
.lattice-count { color: var(--muted); font-size: var(--text-xs); }
.lattice-selected { margin-block: 12px 16px; }
.lattice-selected h3 { margin: 0 0 6px; }
.lattice-selected p { margin: 4px 0; }
.lattice-uri-details { margin-top: 8px; color: var(--muted); font-size: var(--text-sm); }
.lattice-uri-details summary { cursor: pointer; color: var(--accent); }
.lattice-uri-details ul { margin: 6px 0 0; padding-left: 18px; }
.lattice-uri-details code { overflow-wrap: anywhere; }
@media (max-width: 420px) {
  .lattice-graph-toolbar { flex-wrap: wrap; gap: 8px 12px; }
  .lattice-graph-actions { display: contents; }
  .lattice-graph-count { order: 1; }
  .lattice-expand-button { order: 2; }
  .lattice-graph-navigation { order: 3; }
  .lattice-graph-divider { display: none; }
}
</style>
