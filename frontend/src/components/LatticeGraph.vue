<script setup>
import { onMounted, onBeforeUnmount, ref } from 'vue'
import { Network } from 'vis-network/standalone'
const props = defineProps({ concepts: { type: Array, required: true } })
const emit = defineEmits(['select'])
const canvas = ref(null)
let network
function focus(id) {
  network?.selectNodes([id])
  network?.focus(id, { scale: 1, animation: true })
}
function fit() { network?.fit({ animation: true }) }
function zoom(factor) {
  if (network) network.moveTo({ scale: Math.max(.05, Math.min(10, network.getScale() * factor)) })
}
defineExpose({ focus, fit, zoom })
onMounted(() => {
  const nodes = props.concepts.map(c => ({ id: c.id, label: `概念 ${c.id}\n${c.objects.length} 物件 · ${c.attributes.length} 屬性` }))
  const edges = props.concepts.flatMap(c => c.upper.map(id => ({ from: id, to: c.id })))
  const face = getComputedStyle(canvas.value).getPropertyValue('--font-ui').trim()
  network = new Network(canvas.value, { nodes, edges }, {
    height: '400px', physics: false,
    layout: { hierarchical: { direction: 'UD', sortMethod: 'directed' } },
    nodes: { font: { face } },
    edges: { arrows: 'to', smooth: false },
    interaction: { keyboard: { enabled: true, bindToWindow: false, autoFocus: false } },
  })
  network.on('selectNode', ({ nodes }) => emit('select', nodes[0]))
})
onBeforeUnmount(() => network?.destroy())
</script>
<template>
  <div ref="canvas" data-testid="lattice-graph" aria-label="概念格圖" />
</template>

<style scoped>
[data-testid="lattice-graph"] { height: 400px; background: var(--surface); }
</style>
