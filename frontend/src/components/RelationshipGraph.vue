<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { Network } from 'vis-network/standalone'
import GraphNavigation from './GraphNavigation.vue'

const EDGE_LIMIT = 500
const props = defineProps({ data: { type: Object, required: true }, entities: { type: Array, required: true }, active: { type: Boolean, default: false } })
const emit = defineEmits(['select', 'view-all', 'view-tables'])
const canvas = ref(null)
const showEdgeLabels = ref(false)
const selectedEdge = ref(null)
let network
const categories = [
  { id: 'enrollment', label: '選課' }, { id: 'teaching', label: '授課' },
  { id: 'membership', label: '社團成員' }, { id: 'shared-course', label: '共同修課' },
  { id: 'shared-community', label: '共同社團' }, { id: 'friend', label: '好友' },
  { id: 'blood', label: '血緣' },
]
const directLabels = { enrollment: '選課', teaching: '授課', membership: '社團成員' }
const selectedCategories = ref(categories.map(category => category.id))
const statusMessages = computed(() => [
  ['friends', '好友', 'friend'], ['blood', '血緣', 'blood'],
].map(([key, label, category]) => {
  const status = props.data.generation_status?.[key] || 'unknown'
  if (status === 'generated') {
    const count = props.data.edges.filter(edge => edge.category === category).length
    return `${label}已生成（${count} 組）`
  }
  return `${label}${status === 'not_generated' ? '尚未生成' : '生成狀態未知'}`
}))
const filteredEdges = computed(() => props.data.edges.filter(edge => selectedCategories.value.includes(edge.category)))
const graphTruncated = computed(() => filteredEdges.value.length > EDGE_LIMIT)
const shownEdges = computed(() => filteredEdges.value.slice(0, EDGE_LIMIT))
const edgeLabels = computed(() => new Map(shownEdges.value.map(edge => [edge.id, directLabels[edge.category] || edge.label])))
const graphData = computed(() => {
  const edges = shownEdges.value.map(edge => ({ ...edge, label: '' }))
  const pairs = new Map()
  edges.forEach(edge => {
    const key = [edge.from, edge.to].sort().join('\u0000')
    pairs.set(key, (pairs.get(key) || 0) + 1)
  })
  const positions = new Map()
  const separated = edges.map(edge => {
    const key = [edge.from, edge.to].sort().join('\u0000')
    const position = positions.get(key) || 0
    positions.set(key, position + 1)
    if (pairs.get(key) < 2) return edge
    return { ...edge, smooth: { enabled: true,
      type: position % 2 ? 'curvedCCW' : 'curvedCW',
      roundness: 0.16 + Math.floor(position / 2) * 0.12 } }
  })
  return { nodes: props.data.nodes, edges: separated }
})
function showAll() { selectedCategories.value = categories.map(category => category.id) }
function zoom(factor) {
  if (network) network.moveTo({ scale: Math.max(.05, Math.min(10, network.getScale() * factor)) })
}
function fit() { network?.fit() }
// vis-network 沒有公開替換單一連線文字的介面，且重建圖會重跑物理模擬；
// 因此直接更新既有邊的文字選項，再要求重繪，保留版面與視角。
function syncEdgeLabels() {
  if (!canvas.value) return
  canvas.value.dataset.edgeLabels = showEdgeLabels.value ? 'on' : 'off'
  if (!network) return
  let changed = false
  for (const edge of Object.values(network.body.edges)) {
    const label = showEdgeLabels.value ? edgeLabels.value.get(edge.id) : undefined
    if (edge.options.label === label) continue
    edge.options.label = label
    edge.labelModule.labelDirty = true
    changed = true
  }
  if (changed) network.redraw()
}
function render() {
  if (!canvas.value || !props.active) return
  network?.destroy()
  canvas.value.dataset.ready = 'false'
  canvas.value.dataset.nodes = String(graphData.value.nodes.length)
  canvas.value.dataset.edges = String(graphData.value.edges.length)
  const styles = getComputedStyle(canvas.value)
  const color = name => styles.getPropertyValue(name).trim()
  const face = styles.getPropertyValue('--font-ui').trim()
  network = new Network(canvas.value, graphData.value, {
    autoResize: true, height: '100%',
    physics: { barnesHut: { gravitationalConstant: -8000, springLength: 240, springConstant: 0.02, avoidOverlap: 1 },
      stabilization: { iterations: 120 } },
    interaction: { hover: true, keyboard: { enabled: true, bindToWindow: false, autoFocus: false } },
    nodes: { shape: 'dot', size: 18, font: { face, color: color('--ink') }, borderWidth: 2 },
    // 水平文字避免逐邊旋轉畫布造成互動重繪卡頓。
    edges: { smooth: false, color: { color: color('--graph-edge') }, font: { face, size: 11, align: 'horizontal' } },
    groups: { person: { color: { background: color('--person-soft'), border: color('--person') } },
      course: { color: { background: color('--course-soft'), border: color('--course') } },
      community: { color: { background: color('--community-soft'), border: color('--community') } } },
  })
  syncEdgeLabels()
  network.on('click', ({ nodes, edges }) => {
    const edge = filteredEdges.value.find(item => item.id === edges[0])
    selectedEdge.value = !nodes.length && edge ? (directLabels[edge.category] || edge.label) : null
    if (nodes.length) emit('select', props.entities.find(entity => entity.id === nodes[0]))
  })
  network.on('stabilizationIterationsDone', () => {
    if (graphData.value.nodes.length <= 100 && network.getScale() < 0.8) network.moveTo({ scale: 0.8 })
    canvas.value.dataset.ready = 'true'
  })
}
watch(() => props.data, showAll)
onMounted(render)
watch(() => [props.data, props.active, selectedCategories.value.join(',')], () => {
  selectedEdge.value = null
  render()
}, { flush: 'post' })
watch(showEdgeLabels, syncEdgeLabels, { flush: 'post' })
onBeforeUnmount(() => network?.destroy())
</script>

<template>
  <p class="section-description graph-purpose">以圖形檢視人物、課程與社團節點及彼此的關係，可篩選關係類型並點選節點。</p>
  <div class="graph-head">
    <div class="graph-legend">
      <span><i class="dot person" />人物</span>
      <span><i class="dot course" />課程</span>
      <span><i class="dot community" />社團</span>
    </div>
    <p class="graph-status" role="status">{{ statusMessages.join('；') }}。</p>
  </div>
  <div class="graph-toolbar">
    <fieldset class="graph-filters">
      <legend>顯示關係</legend>
      <el-checkbox-group v-model="selectedCategories" aria-label="關係類型">
        <el-checkbox v-for="category in categories" :key="category.id" :value="category.id">
          {{ category.label }}
        </el-checkbox>
      </el-checkbox-group>
      <el-button text @click="showAll">全部顯示</el-button>
    </fieldset>
    <el-checkbox v-model="showEdgeLabels" class="edge-label-toggle">顯示所有連線文字</el-checkbox>
    <GraphNavigation show-fit class="graph-nav" @zoom="zoom" @fit="fit" />
  </div>
  <div v-if="graphTruncated" class="graph-limit" role="note">
    圖形僅繪製前 {{ EDGE_LIMIT }} / {{ filteredEdges.length }} 條關係，這不是完整結果。完整資料請查看：
    <el-button link type="primary" @click="emit('view-all')">人物間關係清單</el-button>
    <el-button link type="primary" @click="emit('view-tables')">六張二元表</el-button>
  </div>
  <div ref="canvas" class="network-canvas" :data-total-edges="filteredEdges.length" data-testid="relationship-graph" aria-label="互動實體關係圖" />
  <p v-if="selectedEdge" class="graph-status">所選關係：{{ selectedEdge }}</p>
</template>

<style scoped>
.graph-purpose { margin: 0 0 12px; }
.graph-head { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 6px 20px; margin-bottom: .5rem; }
.graph-head .graph-legend { padding: 0; margin: 0; }
.graph-toolbar { display: flex; align-items: center; flex-wrap: wrap; gap: .6rem 1rem; margin-bottom: .75rem; }
.graph-filters { display: flex; align-items: center; flex-wrap: wrap; flex: 1 1 640px; gap: .6rem 1rem; margin: 0; padding: .5rem .75rem; border: 1px solid var(--el-border-color); border-radius: 8px; }
@media (min-width: 1200px) {
  .graph-toolbar { flex-wrap: nowrap; }
  .graph-filters { flex: 0 1 auto; }
}
.graph-filters legend { padding: 0 .35rem; font-weight: 600; }
.graph-filters .el-checkbox-group { display: flex; flex-wrap: wrap; gap: 0 1rem; }
.graph-filters .el-checkbox { margin-right: 0; }
.edge-label-toggle { margin-left: auto; }
.graph-status { margin: 0; color: var(--el-text-color-secondary); font-size: var(--text-sm); }
.network-canvas { height: clamp(420px, 50vh, 640px); }
.network-canvas + .graph-status { margin-top: .75rem; }
.graph-limit { margin: 0 0 .75rem; padding: .75rem; border: 1px solid var(--el-color-warning-light-5); border-radius: 8px; color: var(--el-color-warning-dark-2); }
</style>
