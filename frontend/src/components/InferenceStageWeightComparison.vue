<script setup>
import { computed, ref, watch } from 'vue'
import { errorMessage, readStageWeightComparison } from '../api'
import { stageLabels } from '../inferenceLabels'
import FormalWeightExperimentHistory from './FormalWeightExperimentHistory.vue'
import StageVersionInfo from './StageVersionInfo.vue'
import StageWeightChanges from './StageWeightChanges.vue'
import StageWeightComparisonFilters from './StageWeightComparisonFilters.vue'
import StageWeightSummary from './StageWeightSummary.vue'

const props = defineProps({ job: { type: Object, required: true }, stages: { type: Array, required: true } })
const available = computed(() => Object.keys(stageLabels).filter(stage =>
  props.stages.includes(stage) && (stage !== 'S2' || props.job.mode === 'rdfs-with-custom-rules')))
const selectedStages = ref([...available.value])
const selectedPair = ref(['', ''])
const result = ref(null)
const people = ref([])
const loading = ref(false)
const error = ref('')
const selectionMessage = ref('')
const peopleById = computed(() => new Map(people.value.map(person => [person.id, person])))
const pairRequested = computed(() => selectedPair.value.every(Boolean))
const versionEntries = computed(() => result.value ? [
  { name: '資料', label: '共用資料版本', value: result.value.data_version, length: 12 },
  { name: '權重', label: '權重版本', value: result.value.weight_profile?.id ?? '', length: 19 },
] : [])
const pairPeople = stage => stage.pair ? stage.pair.people.map(uri => peopleById.value.get(uri)) : []

watch(() => [selectedStages.value.join(','), selectedPair.value.join(','), props.job.id],
  async (_, __, onCleanup) => {
    if (selectedStages.value.length < 2) {
      result.value = null
      selectionMessage.value = '請至少選擇兩個階段。'
      error.value = ''
      loading.value = false
      return
    }
    let current = true
    onCleanup(() => { current = false })
    loading.value = true
    error.value = ''
    selectionMessage.value = ''
    result.value = null
    try {
      const selectedPeople = pairRequested.value ? selectedPair.value : []
      const saved = await readStageWeightComparison(
        props.job.dataset_id, props.job.id, selectedStages.value, selectedPeople,
      )
      if (current) {
        result.value = saved
        people.value = saved.people
      }
    } catch (failure) {
      if (current) error.value = errorMessage(failure)
    } finally {
      if (current) loading.value = false
    }
  }, { immediate: true },
)
</script>

<template>
  <section class="stage-comparison stack gap-3" aria-label="並排比較推論階段權重" :aria-busy="loading">
    <header class="comparison-head">
      <h3>並排比較推論階段權重</h3>
      <StageVersionInfo v-if="result" :entries="versionEntries" />
    </header>

    <StageWeightComparisonFilters v-model:stages="selectedStages" v-model:pair="selectedPair"
      :available="available" :people="people" />

    <p v-if="loading" class="status-line" role="status">正在比較所選階段</p>
    <p v-if="selectionMessage" class="selection-message" role="status">{{ selectionMessage }}</p>
    <el-alert v-if="error" :title="error" type="error" :closable="false" />

    <template v-if="result">
      <section aria-label="有效配對變動" class="changes-section stack gap-2">
        <h4 class="section-label">全資料集有效配對變動</h4>
        <StageWeightChanges :changes="result.changes" :relation-types="result.relation_types" />
      </section>
      <div class="stage-results auto-grid auto-grid-wide">
        <StageWeightSummary v-for="stage in result.stages" :key="stage.stage" :stage="stage"
          :relation-types="result.relation_types" :pair-people="pairPeople(stage)"
          :selected-pair="selectedPair" />
      </div>
      <FormalWeightExperimentHistory :job="job" :stages="selectedStages"
        :people="pairRequested ? selectedPair : []" :current-result="result" />
    </template>
  </section>
</template>

<style scoped>
.stage-comparison {
  margin-block: 0; padding: var(--space-4);
  border: 0; border-radius: 10px; background: var(--surface);
}
@media (max-width: 620px) {
  .stage-comparison { padding: var(--space-3); }
}
.comparison-head { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: .3rem 1rem; }
.comparison-head h3 { margin: 0; font-size: var(--text-base); line-height: 1.4; font-weight: 600; letter-spacing: .01em; }
.status-line { margin: 0; color: var(--muted); font-size: var(--text-sm); }
.selection-message { margin: 0; color: #7a5200; font-size: var(--text-sm); font-weight: 600; }
.section-label { margin: 0; color: var(--muted); font-size: var(--text-sm); font-weight: 600; }
</style>
