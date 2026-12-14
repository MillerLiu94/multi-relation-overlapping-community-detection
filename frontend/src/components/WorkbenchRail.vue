<script setup>
import './workbench-rail.css'
defineProps({
  sections: { type: Array, required: true },
  active: { type: String, required: true },
})
defineEmits(['select'])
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
      </button>
    </template>
  </nav>
</template>
