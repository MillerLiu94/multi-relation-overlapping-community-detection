<script setup>
import { computed, ref, watch } from 'vue'
import { personLabel } from '../inferenceLabels'
import StageWeightPair from './StageWeightPair.vue'

const props = defineProps({ result: { type: Object, required: true } })
const selected = ref(['', ''])
const page = ref(1)
const pageSize = 20
const peopleById = computed(() => new Map(props.result.people.map(person => [person.id, person])))
const matching = computed(() => {
  const people = selected.value.filter(Boolean)
  const pairs = props.result.pairs.filter(pair => people.every(uri => pair.people.includes(uri)))
  if (people.length === 2 && !pairs.length) {
    return [{ people, total_weight: 0, relationships: {} }]
  }
  return pairs
})
const visible = computed(() => matching.value.slice((page.value - 1) * pageSize, page.value * pageSize))
watch([() => [...selected.value], () => props.result.stage], () => { page.value = 1 })
</script>

<template>
  <section aria-label="階段人物配對" class="stage-pairs">
    <h4>人物配對與權重</h4>
    <div v-if="result.people.length >= 2" class="pair-filters">
      <div v-for="(label, index) in ['第一位人物', '第二位人物']" :key="label">
        <span>{{ label }}</span>
        <el-select v-model="selected[index]" :aria-label="label" placeholder="全部人物" filterable clearable>
          <el-option v-for="person in result.people" :key="person.id" :value="person.id"
            :disabled="person.id === selected[1 - index]" :label="`${personLabel(person)} · ${person.id}`" />
        </el-select>
      </div>
    </div>
    <p v-if="result.people.length < 2">可用人物不足兩位</p>
    <p v-else-if="!visible.length">選擇兩位人物，可查看沒有關係事實的配對。</p>
    <StageWeightPair v-for="pair in visible" :key="JSON.stringify([result.stage, pair.people])"
      :pair="pair" :people="pair.people.map(uri => peopleById.get(uri))" :types="result.relation_types" />
    <el-pagination v-if="matching.length > pageSize" v-model:current-page="page"
      :page-size="pageSize" :total="matching.length" :pager-count="5" layout="prev, pager, next" />
  </section>
</template>

<style scoped>
.stage-pairs { display: grid; gap: .6rem; min-width: 0; }
.stage-pairs h4, .stage-pairs p { margin: 0; }
.pair-filters {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 13rem), 1fr));
  gap: .6rem; max-width: 42rem;
}
.pair-filters div { display: grid; min-width: 0; gap: .25rem; }
</style>
