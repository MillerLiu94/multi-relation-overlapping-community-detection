<script setup>
import { stageLabels } from '../inferenceLabels'
import StageWeightPair from './StageWeightPair.vue'

defineProps({
  stage: { type: Object, required: true },
  relationTypes: { type: Object, required: true },
  pairPeople: { type: Array, default: () => [] },
  selectedPair: { type: Array, required: true },
})

const coverageLabel = { complete: '涵蓋完整', not_generated: '尚未生成', unknown: '涵蓋狀態未知' }
const coverageText = value => coverageLabel[value] ?? '涵蓋狀態未知'
const coverageTone = value => value === 'complete' ? 'complete' : 'incomplete'
const factText = state => state === 'available' ? '已取得' : '無法取得'
</script>

<template>
  <section class="stage-result stack gap-2" :aria-label="`${stageLabels[stage.stage]} 階段摘要`">
    <header class="stage-head">
      <h4>{{ stageLabels[stage.stage] }}</h4>
      <span class="fact-state" :class="stage.fact_state === 'available' ? 'available' : 'unavailable'">
        <span class="state-dot" aria-hidden="true"></span>階段事實：{{ factText(stage.fact_state) }}
      </span>
    </header>
    <dl class="coverage">
      <div v-for="(type, kind) in relationTypes" :key="kind" class="coverage-row">
        <dt>{{ kind }} {{ type.label }}</dt>
        <dd :class="coverageTone(stage.coverage[kind])">
          <span class="state-dot" aria-hidden="true"></span>{{ coverageText(stage.coverage[kind]) }}
        </dd>
      </div>
    </dl>
    <p v-if="!stage.coverage_complete" class="notice warning">此階段結果涵蓋不完整</p>
    <details v-if="stage.issues.length" class="issues">
      <summary>此階段資料問題（{{ stage.issues.length }} 筆）</summary>
      <ul>
        <li v-for="(issue, index) in stage.issues" :key="index">
          <strong>{{ issue.affects.join('、') }}</strong> {{ issue.message }}
          <code>{{ issue.subject }} {{ issue.predicate }} {{ issue.object }}</code>
        </li>
      </ul>
    </details>
    <p v-if="selectedPair.every(Boolean) && !stage.pair" class="notice">找不到所選人物配對。</p>
    <div v-if="stage.pair" class="pair-section">
      <StageWeightPair :pair="stage.pair" :people="pairPeople" :types="relationTypes" />
    </div>
  </section>
</template>

<style scoped>
.stage-result {
  align-content: start;
  padding: .75rem .85rem; border-radius: var(--radius-sm);
  background: linear-gradient(180deg, #fff 0%, #fbfcfd 100%);
  overflow-wrap: anywhere;
}
.stage-head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: .3rem .75rem; }
.stage-head h4 { margin: 0; font-size: var(--text-base); line-height: 1.45; font-weight: 600; }
.fact-state { display: inline-flex; align-items: center; gap: .35rem; color: var(--success); font-size: var(--text-xs); font-weight: 600; }
.fact-state.unavailable { color: #7a5200; }
.state-dot { flex: none; width: 6px; height: 6px; border-radius: 50%; background: currentColor; }
.coverage { display: grid; margin: 0; }
.coverage-row { display: flex; align-items: baseline; justify-content: space-between; gap: .75rem; padding-block: .32rem; font-size: var(--text-sm); }
.coverage-row + .coverage-row { border-top: 1px solid var(--line); }
.coverage dt { font-weight: 500; }
.coverage dd { display: inline-flex; align-items: center; gap: .35rem; margin: 0; color: var(--muted); font-size: var(--text-xs); font-weight: 600; white-space: nowrap; }
.coverage dd.complete { color: var(--success); }
.coverage dd.incomplete { color: #7a5200; }
.notice { margin: 0; color: var(--muted); font-size: var(--text-sm); }
.notice.warning { color: #7a5200; font-weight: 600; }
.issues summary { width: fit-content; cursor: pointer; color: var(--muted); font-size: var(--text-sm); }
.issues ul { margin: .35rem 0 0; padding-left: 1.15rem; font-size: var(--text-sm); }
.issues li code { display: block; margin-top: .1rem; }
.pair-section { padding-top: .55rem; border-top: 1px solid var(--line); }
</style>
