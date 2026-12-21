<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { Network } from 'vis-network/standalone'
import GraphNavigation from './GraphNavigation.vue'
import './graph.css'

const EDGE_LIMIT = 500
const props = defineProps({ data: { type: Object, required: true }, entities: { type: Array, required: true }, active: { type: Boolean, default: false } })
const emit = defineEmits(['select', 'view-all', 'view-tables'])
const canvas = ref(null)
const showEdgeLabels = ref(true)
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
const graphData = computed(() => {
  const edges = filteredEdges.value.slice(0, EDGE_LIMIT)
    .map(edge => ({ ...edge, label: showEdgeLabels.value ? (directLabels[edge.category] || edge.label) : '' }))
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
    edges: { smooth: false, color: { color: color('--graph-edge') }, font: { face, size: 11, align: 'middle' } },
    groups: { person: { color: { background: color('--person-soft'), border: color('--person') } },
      course: { color: { background: color('--course-soft'), border: color('--course') } },
      community: { color: { background: color('--community-soft'), border: color('--community') } } },
  })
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
watch(() => [props.data, props.active, selectedCategories.value.join(','), showEdgeLabels.value], () => {
  selectedEdge.value = null
  render()
}, { flush: 'post' })
onBeforeUnmount(() => network?.destroy())
</script>

<template>
  <fieldset class="graph-filters">
    <legend>顯示關係</legend>
    <el-checkbox-group v-model="selectedCategories" aria-label="關係類型">
      <el-checkbox v-for="category in categories" :key="category.id" :value="category.id">
        {{ category.label }}
      </el-checkbox>
    </el-checkbox-group>
    <el-button text @click="showAll">全部顯示</el-button>
  </fieldset>
  <p class="graph-status" role="status">{{ statusMessages.join('；') }}。</p>
  <div class="graph-options">
    <el-checkbox v-model="showEdgeLabels">顯示所有連線文字</el-checkbox>
    <span>拖曳畫面或使用縮放按鈕瀏覽；點選連線可查看關係。</span>
  </div>
  <div v-if="graphTruncated" class="graph-limit" role="note">
    圖形僅繪製前 {{ EDGE_LIMIT }} / {{ filteredEdges.length }} 條關係，這不是完整結果。完整資料請查看：
    <el-button link type="primary" @click="emit('view-all')">人物間關係清單</el-button>
    <el-button link type="primary" @click="emit('view-tables')">六張二元表</el-button>
  </div>
  <GraphNavigation show-fit @zoom="zoom" @fit="fit" />
  <div ref="canvas" class="network-canvas" :data-total-edges="filteredEdges.length" data-testid="relationship-graph" aria-label="互動實體關係圖" />
  <p v-if="selectedEdge" class="graph-status">所選關係：{{ selectedEdge }}</p>
</template>

<style scoped>
.graph-filters { display: flex; align-items: center; flex-wrap: wrap; gap: .6rem 1rem; margin: 0 0 .75rem; padding: .5rem .75rem; border: 1px solid var(--el-border-color); border-radius: 8px; }
.graph-filters legend { padding: 0 .35rem; font-weight: 600; }
.graph-filters .el-checkbox-group { display: flex; flex-wrap: wrap; gap: 0 1rem; }
.graph-filters .el-checkbox { margin-right: 0; }
.graph-status { margin: 0 0 .75rem; color: var(--el-text-color-secondary); }
.graph-options { display: flex; flex-wrap: wrap; align-items: center; gap: .25rem 1rem; margin-bottom: .75rem; color: var(--el-text-color-secondary); font-size: var(--text-sm); }
.network-canvas { height: clamp(480px, 65vh, 680px); }
.network-canvas + .graph-status { margin-top: .75rem; }
.graph-limit { margin: 0 0 .75rem; padding: .75rem; border: 1px solid var(--el-color-warning-light-5); border-radius: 8px; color: var(--el-color-warning-dark-2); }
</style>
