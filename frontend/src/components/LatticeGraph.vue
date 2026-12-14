<script setup>
import { onMounted, onBeforeUnmount, ref, watch } from 'vue'
import { Network } from 'vis-network/standalone'
import { attributeLabel, createEntityLabels } from '../latticeLabels'
const props = defineProps({
  concepts: { type: Array, required: true },
  entities: { type: Array, default: () => [] },
  height: { type: Number, default: 400 },
})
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
function build() {
  const labelOf = createEntityLabels(props.entities)
  const nodes = props.concepts.map(concept => {
    const objects = concept.objects.map(labelOf)
    const attributes = concept.attributes.map(attributeLabel)
    const objectText = objects.length
      ? `${objects.slice(0, 3).join('、')}${objects.length > 3 ? ` 等 ${objects.length} 個` : ''}`
      : '空集合'
    const attributeText = attributes.length
      ? `${attributes.slice(0, 2).join('、')}${attributes.length > 2 ? ` 等 ${attributes.length} 項` : ''}`
      : '無共同屬性'
    return {
      id: concept.id,
      label: `概念 ${concept.id}\n${concept.objects.length} 物件 · ${concept.attributes.length} 屬性`,
      title: `概念 ${concept.id} · ${objectText} · ${attributeText}`,
    }
  })
  const edges = props.concepts.flatMap(concept => concept.upper.map(id => ({ from: id, to: concept.id })))
  const face = getComputedStyle(canvas.value).getPropertyValue('--font-ui').trim()
  network = new Network(canvas.value, { nodes, edges }, {
    height: `${props.height}px`,
    width: '100%',
    physics: false,
    layout: { hierarchical: { direction: 'UD', sortMethod: 'directed' } },
    nodes: { font: { face, size: 15 } },
    edges: { arrows: 'to', smooth: false },
    interaction: { hover: true, tooltipDelay: 150, keyboard: { enabled: true, bindToWindow: false, autoFocus: false } },
  })
  network.on('selectNode', ({ nodes: selected }) => emit('select', selected[0]))
}
defineExpose({ focus, fit, zoom })
onMounted(build)
watch(() => props.height, height => {
  if (!network) return
  network.setSize('100%', `${height}px`)
  network.redraw()
  network.fit({ animation: false })
})
onBeforeUnmount(() => network?.destroy())
</script>
<template>
  <div ref="canvas" data-testid="lattice-graph" :style="{ height: `${height}px` }" aria-label="概念格圖" />
</template>
<style scoped>
[data-testid="lattice-graph"] { width: 100%; background: var(--surface); }
</style>
