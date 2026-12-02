<script setup>
const props = defineProps({ result: { type: Object, required: true } })
const statusText = { complete: '涵蓋完整', not_generated: '尚未生成', unknown: '涵蓋狀態未知' }
const absenceText = value => value === 0 ? '未列配對判為 0' : '未列配對保留未知'
</script>

<template>
  <section class="coverage" aria-label="逐類配對判讀">
    <h3>逐類配對判讀</h3>
    <ul>
      <li v-for="(type, id) in result.relation_types" :key="id">
        <strong>{{ id }} {{ type.label }}</strong>
        <span>{{ statusText[result.coverage[id]] }}</span>
        <span>{{ absenceText(result.absence_interpretation[id]) }}</span>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.coverage { display: grid; gap: .45rem; }
.coverage h3 { margin: .2rem 0 0; }
.coverage ul { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 14rem), 1fr)); gap: .4rem; margin: 0; padding: 0; list-style: none; }
.coverage li { display: grid; gap: .15rem; padding: .55rem .7rem; border: 1px solid var(--line); border-radius: 7px; background: var(--surface); font-size: var(--text-sm); }
.coverage li span { color: var(--muted); }
</style>
