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
</script>

<template>
  <article :aria-label="title" class="stage-pair">
    <header>
      <h5>{{ title }}</h5>
      <strong>權重合計 {{ pair.total_weight }}</strong>
    </header>
    <p v-if="!pair.total_weight">本階段無可計權重的事實</p>
    <ul class="people">
      <li v-for="person in people" :key="person.id"><code>{{ person.id }}</code></li>
    </ul>
    <ul class="relationships">
      <li v-for="row in rows" :key="row.kind">
        <details v-if="row.fact_status === 'acquired'">
          <summary>
            <strong>{{ row.kind }} {{ row.label }}</strong>
            <span>{{ row.counted ? '已取得並計入' : '已取得，未計入' }}</span>
            <span>計入權重 {{ row.weight }}</span>
          </summary>
          <ul v-if="row.shared_entities.length">
            <li v-for="entity in row.shared_entities" :key="entity.id">
              {{ entity.label === entity.id ? '' : entity.label }} <code>{{ entity.id }}</code>
            </li>
          </ul>
          <template v-for="(facts, label) in { '階段關係事實': row.facts, '可追溯支持事實': row.supporting_facts }" :key="label">
            <div v-if="facts.length" class="facts">
              <strong>{{ label }}</strong>
              <ul>
                <li v-for="fact in facts" :key="JSON.stringify(fact.triple)">
                  <span>{{ inferenceSourceLabels[fact.source] || stageLabels[fact.source] || fact.source }}</span>
                  <code>{{ fact.triple.join(' ') }}</code>
                </li>
              </ul>
            </div>
          </template>
        </details>
        <div v-else class="unavailable">
          <strong>{{ row.kind }} {{ row.label }}</strong>
          <span>本階段未取得</span>
          <span>計入權重 0</span>
        </div>
      </li>
    </ul>
  </article>
</template>

<style scoped>
.stage-pair { border: 0; border-top: 1px solid var(--line); border-radius: 0; padding: .7rem 0 0; }
header { display: flex; flex-wrap: wrap; justify-content: space-between; gap: .3rem 1rem; }
h5 { margin: 0; font-size: var(--text-md); }
p, .people, .relationships { margin: .35rem 0 0; }
.people, .relationships { padding: 0; list-style: none; }
.people, .relationships span { color: var(--muted); font-size: var(--text-sm); }
.relationships > li { border-top: 1px solid var(--line); padding: .35rem 0; }
summary { cursor: pointer; }
summary > *, .unavailable > * { display: inline-block; margin-right: .55rem; }
.facts { margin: .5rem 0; }
.facts ul { padding-left: 1.3rem; margin: .25rem 0; }
.facts li code { display: block; }
</style>
