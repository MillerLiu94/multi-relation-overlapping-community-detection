<script setup>
import { computed } from 'vue'
import { inferenceSourceLabels, personLabel, stageLabels } from '../inferenceLabels'

const props = defineProps({
  pair: { type: Object, required: true },
  people: { type: Array, required: true },
  types: { type: Object, required: true },
})
const title = computed(() => props.people.map(personLabel).join(' ↔ '))
const rows = computed(() => Object.entries(props.types).map(([kind, type]) => ({
  kind, label: type.label, ...props.pair.relationships[kind],
})))
const sourceLabel = source => inferenceSourceLabels[source] || stageLabels[source] || source
</script>

<template>
  <article :aria-label="title" class="stage-pair stack gap-2">
    <header class="pair-head">
      <h5>{{ title }}</h5>
      <strong class="pair-weight">權重合計 {{ pair.total_weight }}</strong>
    </header>
    <p v-if="!pair.total_weight" class="pair-empty">本階段無可計權重的事實</p>
    <details class="people-detail">
      <summary>人物 URI</summary>
      <ul class="people">
        <li v-for="person in people" :key="person.id"><code>{{ person.id }}</code></li>
      </ul>
    </details>
    <ul class="relationships">
      <li v-for="row in rows" :key="row.kind">
        <details v-if="row.fact_status === 'acquired'" class="relation">
          <summary class="relation-summary">
            <span class="relation-name">{{ row.kind }} {{ row.label }}</span>
            <span class="relation-state" :class="row.counted ? 'counted' : 'uncounted'">
              {{ row.counted ? '已取得並計入' : '已取得，未計入' }}
            </span>
            <span class="relation-weight">計入權重 <strong>{{ row.weight }}</strong></span>
            <span class="relation-mark" aria-hidden="true"></span>
          </summary>
          <div class="relation-body stack gap-2">
            <div v-if="row.shared_entities.length" class="shared">
              <ul>
                <li v-for="entity in row.shared_entities" :key="entity.id">
                  {{ entity.label === entity.id ? '' : entity.label }} <code>{{ entity.id }}</code>
                </li>
              </ul>
            </div>
            <template v-for="(facts, label) in { '階段關係事實': row.facts, '可追溯支持事實': row.supporting_facts }" :key="label">
              <div v-if="facts.length" class="facts">
                <strong>{{ label }}</strong>
                <ul>
                  <li v-for="fact in facts" :key="JSON.stringify(fact.triple)">
                    <span class="source-label">{{ sourceLabel(fact.source) }}</span>
                    <code>{{ fact.triple.join(' ') }}</code>
                  </li>
                </ul>
              </div>
            </template>
          </div>
        </details>
        <div v-else class="relation-summary unavailable">
          <strong class="relation-name">{{ row.kind }} {{ row.label }}</strong>
          <span class="relation-state unavailable-state">本階段未取得</span>
          <span class="relation-weight">計入權重 <strong>0</strong></span>
        </div>
      </li>
    </ul>
  </article>
</template>

<style scoped>
.stage-pair { container-type: inline-size; }
.pair-head { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: .2rem .75rem; }
h5 { margin: 0; font-size: var(--text-base); font-weight: 600; line-height: 1.45; overflow-wrap: anywhere; }
.pair-weight { font-size: var(--text-sm); font-weight: 600; font-variant-numeric: tabular-nums; white-space: nowrap; }
.pair-empty { margin: 0; color: var(--muted); font-size: var(--text-sm); }
.people-detail { color: var(--muted); font-size: var(--text-xs); }
.people-detail summary { width: fit-content; cursor: pointer; }
.people-detail summary:hover { color: var(--ink); }
.people { display: grid; gap: .15rem; margin: .3rem 0 0; padding: 0; list-style: none; }
.people code { font-size: var(--text-xs); overflow-wrap: anywhere; }
.relationships { display: grid; margin: 0; padding: 0; list-style: none; border-top: 1px solid var(--line); }
.relationships > li + li { border-top: 1px solid var(--line); }
.relation-summary {
  display: grid; grid-template-columns: minmax(0, 1fr) 6.75rem 6.25rem 1rem;
  align-items: center; gap: .1rem .6rem; padding-block: .42rem; cursor: pointer;
}
summary.relation-summary { list-style: none; }
summary.relation-summary::-webkit-details-marker { display: none; }
.relation-name { min-width: 0; font-size: var(--text-sm); font-weight: 500; overflow-wrap: anywhere; }
.relation-state { font-size: var(--text-xs); font-weight: 600; white-space: nowrap; }
.relation-state.counted { color: var(--success); }
.relation-state.uncounted { color: #7a5200; }
.relation-state.unavailable-state { color: var(--muted); }
.relation-weight { justify-self: end; color: var(--muted); font-size: var(--text-xs); white-space: nowrap; font-variant-numeric: tabular-nums; }
.relation-weight strong { color: var(--ink); font-weight: 600; }
.relation-mark {
  justify-self: end; width: 0; height: 0;
  border-top: 4px solid transparent; border-bottom: 4px solid transparent; border-left: 5px solid var(--muted);
  transition: transform .16s ease;
}
details[open] > .relation-summary .relation-mark { transform: rotate(90deg); }
.unavailable { cursor: default; }
.relation-body { padding-bottom: .55rem; }
.shared ul, .facts ul { display: grid; gap: .2rem; margin: 0; padding-left: 1.15rem; }
.shared li, .facts li { font-size: var(--text-sm); line-height: 1.6; }
.shared code { font-size: var(--text-xs); color: var(--muted); overflow-wrap: anywhere; }
.facts strong { display: block; margin-bottom: .15rem; color: var(--muted); font-size: var(--text-xs); font-weight: 600; }
.source-label { display: inline-block; margin-right: .35rem; padding: 1px 6px; border-radius: var(--radius-xs); background: var(--surface-soft); color: var(--ink); font-size: var(--text-xs); font-weight: 600; }
.facts code { display: block; margin-top: .1rem; font-size: var(--text-xs); overflow-wrap: anywhere; }
@container (max-width: 420px) {
  .relation-summary {
    grid-template-columns: minmax(0, 1fr) auto 1rem;
    grid-template-areas: "name weight mark" "state state state";
    row-gap: .15rem; align-items: baseline;
  }
  .relation-name { grid-area: name; }
  .relation-state { grid-area: state; }
  .relation-weight { grid-area: weight; }
  .relation-mark { grid-area: mark; align-self: center; }
}
@media (prefers-reduced-motion: reduce) {
  .relation-mark { transition: none; }
}
</style>
