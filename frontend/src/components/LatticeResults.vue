<script setup>
import { computed, ref, watch } from 'vue'
import LatticeGraph from './LatticeGraph.vue'
import GraphNavigation from './GraphNavigation.vue'
const props = defineProps({ result: { type: Object, required: true } })
const names = { people: '人物', courses: '課程', communities: '社團' }
const tab = ref('people'), query = ref(''), loaded = ref({}), limit = ref(50)
const selected = ref(null), graph = ref(null)
const concepts = computed(() => props.result.lattices[tab.value].concepts)
const selectedConcept = computed(() => concepts.value.find(c => c.id === selected.value))
const matches = computed(() => {
  const text = query.value.trim().toLocaleLowerCase()
  return text ? concepts.value.filter(c => [String(c.id), ...c.objects, ...c.attributes]
    .some(value => value.toLocaleLowerCase().includes(text))) : concepts.value
})
const visible = computed(() => matches.value.slice(0, limit.value))
function loadMore(event) {
  const list = event.currentTarget
  if (list.scrollTop + list.clientHeight >= list.scrollHeight - 100) limit.value += 50
}
function select(id) { selected.value = id; graph.value?.focus(id) }
watch([tab, query, () => props.result], () => { limit.value = 50 })
watch([tab, () => props.result], () => { selected.value = null })
watch(() => props.result, () => { loaded.value = {} })
</script>
<template>
  <el-tabs v-model="tab">
    <el-tab-pane v-for="(name, key) in names" :key="key" :label="name" :name="key" />
  </el-tabs>
  <div v-if="concepts.length > 256 && !loaded[tab]">
    <p>此圖有 {{ concepts.length }} 個節點，載入可能影響瀏覽器效能。</p>
    <el-button @click="loaded[tab] = true">載入完整圖</el-button>
  </div>
  <template v-else>
    <section class="lattice-graph-panel" aria-label="概念格圖表">
      <div class="lattice-graph-toolbar">
        <div class="lattice-graph-count">
          <span class="lattice-graph-count__dot" aria-hidden="true" />
          <span>共 <strong>{{ concepts.length }}</strong> 個概念</span>
        </div>
        <GraphNavigation show-fit @zoom="graph?.zoom($event)" @fit="graph?.fit()" />
      </div>
      <LatticeGraph ref="graph" :key="`${result.id}-${tab}`" :concepts="concepts" @select="selected = $event" />
    </section>
  </template>
  <section v-if="selectedConcept" aria-label="選取的概念">
    <h3>概念 {{ selectedConcept.id }}</h3>
    <p>物件：{{ selectedConcept.objects.join('、') || '空集合' }}</p>
    <p>共同屬性：{{ selectedConcept.attributes.join('、') || '空集合' }}</p>
  </section>
  <el-input v-model="query" aria-label="搜尋概念" placeholder="搜尋概念編號、物件或屬性" clearable />
  <p>符合 {{ matches.length }} 個概念</p>
  <div :key="`${tab}-${query}`" class="lattice-concept-list" role="region" aria-label="概念清單" tabindex="0" @scroll="loadMore">
  <el-collapse>
    <el-collapse-item v-for="concept in visible" :key="concept.id" :title="`概念 ${concept.id}`" :name="concept.id">
      <p>物件：{{ concept.objects.join('、') || '空集合' }}</p>
      <p>共同屬性：{{ concept.attributes.join('、') || '空集合' }}</p>
      <p>直接上方：{{ concept.upper.join('、') || '無' }}；直接下方：{{ concept.lower.join('、') || '無' }}</p>
      <el-button v-if="graph" @click.stop="select(concept.id)">在圖中定位</el-button>
    </el-collapse-item>
  </el-collapse>
  </div>
</template>

<style scoped>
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

.lattice-graph-count {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  color: var(--muted);
  font-size: var(--text-sm);
}

.lattice-graph-count strong { color: var(--ink); font-size: 1rem; }
.lattice-graph-count__dot { width: 8px; height: 8px; border-radius: 50%; background: var(--person); }

@media (max-width: 420px) {
  .lattice-graph-toolbar { align-items: flex-start; flex-direction: column; }
}
</style>

