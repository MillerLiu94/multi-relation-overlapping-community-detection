<script setup>
import { stageLabels } from '../inferenceLabels'

defineProps({
  changes: { type: Array, required: true },
  relationTypes: { type: Object, required: true },
})

const changedCount = change => Object.values(change.relationships)
  .filter(counts => counts.added || counts.removed).length

function summary(change) {
  const changed = changedCount(change)
  if (!changed) return '四類關係皆無變動'
  return changed === Object.keys(change.relationships).length ? '四類關係皆有變動' : `${changed} 類關係有變動`
}
</script>

<template>
  <div class="delta-list">
    <article v-for="change in changes" :key="`${change.from_stage}-${change.to_stage}`" class="delta-card">
      <header class="delta-head">
        <strong class="delta-title">{{ stageLabels[change.from_stage] }} → {{ stageLabels[change.to_stage] }}</strong>
        <span class="delta-summary" :class="{ changed: changedCount(change) }">{{ summary(change) }}</span>
      </header>
      <table class="delta-table">
        <thead>
          <tr>
            <th scope="col" class="delta-corner">關係</th>
            <th scope="col" class="delta-number">新增</th>
            <th scope="col" class="delta-number">減少</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="(counts, kind) in change.relationships" :key="kind">
            <th scope="row">{{ kind }} {{ relationTypes[kind]?.label }}</th>
            <td class="delta-number" :class="{ zero: counts.added === 0 }">{{ counts.added }}</td>
            <td class="delta-number" :class="{ zero: counts.removed === 0 }">{{ counts.removed }}</td>
          </tr>
        </tbody>
      </table>
    </article>
  </div>
</template>

<style scoped>
.delta-list { --delta-emphasis: #294c63; display: grid; gap: .55rem; }
.delta-card {
  display: grid; gap: .55rem 1.15rem; align-items: center; min-width: 0;
  padding: .65rem .8rem; border-radius: 8px;
  background: linear-gradient(180deg, #fff 0%, #fbfcfd 100%);
}
.delta-head { display: grid; gap: .15rem; min-width: 0; }
.delta-title { font-size: var(--text-base); font-weight: 600; line-height: 1.45; }
.delta-summary { color: var(--muted); font-size: var(--text-sm); }
.delta-summary.changed { color: var(--delta-emphasis); font-weight: 600; }
.delta-table { width: 100%; border-collapse: collapse; font-size: var(--text-sm); }
.delta-table th, .delta-table td { padding: .22rem .3rem; }
.delta-table thead th { color: var(--muted); font-size: var(--text-xs); font-weight: 600; text-align: left; border-bottom: 1px solid var(--line); }
.delta-table tbody th { color: var(--ink); font-weight: 500; text-align: left; }
.delta-table tbody tr + tr th, .delta-table tbody tr + tr td { border-top: 1px solid var(--line); }
.delta-table .delta-number { width: 3.25rem; text-align: right; font-variant-numeric: tabular-nums; }
.delta-table td.zero { color: var(--muted); }
.delta-table td:not(.zero) { color: var(--delta-emphasis); font-weight: 700; }
@media (min-width: 760px) {
  .delta-card { grid-template-columns: minmax(10rem, 1fr) minmax(0, 1.4fr); }
}
</style>
