<script setup>
defineProps({
  entries: { type: Array, required: true },
})

const shorten = (value, length) => {
  const text = value || ''
  return text.length > length ? `${text.slice(0, length)}…` : text
}
</script>

<template>
  <details class="version-box">
    <summary>
      版本資訊
      <span class="version-short">
        <span v-for="entry in entries" :key="entry.label">{{ entry.name }} {{ shorten(entry.value, entry.length) }}</span>
      </span>
    </summary>
    <dl class="version-full">
      <div v-for="entry in entries" :key="entry.label">
        <dt>{{ entry.label }}</dt><dd><code>{{ entry.value }}</code></dd>
      </div>
    </dl>
  </details>
</template>

<style scoped>
.version-box { min-width: 0; max-width: 100%; color: var(--muted); font-size: var(--text-xs); line-height: 1.5; }
.version-box summary { width: fit-content; max-width: 100%; margin-left: auto; padding-block: 2px; cursor: pointer; font-weight: 600; }
.version-box summary:hover { color: var(--ink); }
.version-box summary:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; border-radius: 2px; }
.version-short { display: inline-flex; flex-wrap: wrap; gap: 0 .65rem; font-weight: 400; vertical-align: baseline; }
.version-full { display: grid; gap: .3rem; margin: .45rem 0 0; padding: .5rem .6rem; border-radius: 6px; background: var(--surface); }
.version-full div { display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: .4rem; }
.version-full dt { color: var(--muted); white-space: nowrap; }
.version-full dd { min-width: 0; margin: 0; }
.version-full code { overflow-wrap: anywhere; }
@media (max-width: 640px) {
  .version-box summary { margin-left: 0; }
}
</style>
