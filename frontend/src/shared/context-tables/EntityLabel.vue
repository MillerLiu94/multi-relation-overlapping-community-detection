<script setup>
defineProps({ item: { type: Object, required: true } })
</script>

<template>
  <span>{{ item.label }}</span>
  <details v-if="item.uri && item.uri !== item.label" class="entity-uri">
    <summary>URI</summary><span>{{ item.uri }}</span>
  </details>
</template>

<style scoped>
.entity-uri { font-size: var(--text-sm); font-weight: normal; overflow-wrap: anywhere; }
.entity-uri summary { cursor: pointer; }
</style>
