<script setup>
import { computed } from 'vue'
import { railTones } from '../flowStatus.js'
import './workbench-rail.css'

const props = defineProps({
  sections: { type: Array, required: true },
  active: { type: String, required: true },
  statuses: { type: Object, default: () => ({}) },
})
defineEmits(['select'])

const markers = computed(() => {
  const result = {}
  for (const item of props.sections) {
    const tone = railTones[item.key]?.[props.statuses[item.key]]
    if (tone) result[item.key] = `rail-status-${tone}`
  }
  return result
})
</script>

<template>
  <nav class="workbench-rail" role="tablist" aria-orientation="vertical" aria-label="資料集檢視區段">
    <template v-for="item in sections" :key="item.key">
      <span v-if="item.group" class="rail-group" aria-hidden="true">{{ item.group }}</span>
      <button type="button" role="tab" class="rail-item"
        :class="{ active: active === item.key }" :aria-selected="active === item.key"
        :aria-label="item.label" @click="$emit('select', item.key)">
        <el-icon aria-hidden="true"><component :is="item.icon" /></el-icon>
        <span>{{ item.short }}</span>
        <span v-if="markers[item.key]" class="rail-status" :class="markers[item.key]" aria-hidden="true" />
      </button>
    </template>
  </nav>
</template>
