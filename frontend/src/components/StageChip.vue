<script setup>
import { Check } from '@element-plus/icons-vue'

defineProps({
  stage: { type: String, required: true },
  label: { type: String, required: true },
  selected: Boolean,
})
defineEmits(['select'])
</script>

<template>
  <button type="button" class="stage-chip" :class="{ active: selected }" :aria-pressed="selected"
    @click="$emit('select', stage)">
    <el-icon v-if="selected" aria-hidden="true"><Check /></el-icon><span>{{ label }}</span>
  </button>
</template>

<style scoped>
.stage-chip {
  display: inline-flex; align-items: center; gap: .35rem;
  min-height: 36px; padding: .35rem .8rem;
  border: 1px solid var(--line); border-radius: 999px;
  background: var(--surface); color: var(--ink);
  font: inherit; font-size: var(--text-sm); line-height: 1.45;
  cursor: pointer; transition: background-color .16s ease, border-color .16s ease, color .16s ease;
}
.stage-chip:hover { border-color: #b7c6d2; background: #f8fafb; }
.stage-chip.active { border-color: var(--accent); background: var(--accent-soft); color: var(--accent); font-weight: 600; }
.stage-chip:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.stage-chip .el-icon { font-size: 14px; }
@media (prefers-reduced-motion: reduce) {
  .stage-chip { transition: none; }
}
</style>
