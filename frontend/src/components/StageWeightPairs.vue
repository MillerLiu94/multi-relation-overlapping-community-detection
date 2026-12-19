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
  <section aria-label="階段人物配對" class="stage-pairs stack gap-2">
    <div class="pairs-head">
      <h4 class="section-label">人物配對與權重</h4>
      <span v-if="result.people.length >= 2" class="pairs-hint">未選人物時列出全部配對</span>
    </div>
    <div v-if="result.people.length >= 2" class="filters" role="group" aria-label="人物配對篩選">
      <div v-for="(label, index) in ['第一位人物', '第二位人物']" :key="label" class="field">
        <span class="field-label" aria-hidden="true">{{ label }}</span>
        <el-select v-model="selected[index]" :aria-label="label" placeholder="全部人物" filterable clearable>
          <el-option v-for="person in result.people" :key="person.id" :value="person.id"
            :disabled="person.id === selected[1 - index]"
            :label="`${personLabel(person)} · ${person.id}`" />
        </el-select>
      </div>
    </div>
    <p v-if="result.people.length < 2" class="notice">可用人物不足兩位</p>
    <p v-else-if="!visible.length" class="notice">選擇兩位人物，可查看沒有關係事實的配對。</p>
    <div v-if="visible.length" class="pair-list stack gap-2">
      <StageWeightPair v-for="pair in visible" :key="JSON.stringify([result.stage, pair.people])"
        class="pair-card" :pair="pair" :people="pair.people.map(uri => peopleById.get(uri))"
        :types="result.relation_types" />
    </div>
    <el-pagination v-if="matching.length > pageSize" v-model:current-page="page"
      :page-size="pageSize" :total="matching.length" :pager-count="5" layout="prev, pager, next" />
  </section>
</template>

<style scoped>
.pairs-head { display: flex; flex-wrap: wrap; align-items: baseline; gap: .15rem .5rem; }
.section-label { margin: 0; color: var(--muted); font-size: var(--text-sm); font-weight: 600; }
.pairs-hint { color: var(--muted); font-size: var(--text-xs); }
.notice { margin: 0; color: var(--muted); font-size: var(--text-sm); }
.pair-card {
  padding: .7rem .85rem; border-radius: var(--radius-sm);
  background: linear-gradient(180deg, #fff 0%, #fbfcfd 100%);
}
</style>
