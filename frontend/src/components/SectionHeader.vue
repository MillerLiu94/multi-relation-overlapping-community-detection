<script setup>
defineProps({
  title: { type: String, required: true },
  description: { type: String, default: '' },
})
</script>

<template>
  <header class="section-head">
    <div class="section-head-text">
      <div class="section-head-line">
        <h2>{{ title }}</h2>
        <slot name="status" />
      </div>
      <p v-if="$slots.description || description" class="section-description"><slot name="description">{{ description }}</slot></p>
    </div>
    <div v-if="$slots.actions" class="section-head-actions"><slot name="actions" /></div>
  </header>
</template>
