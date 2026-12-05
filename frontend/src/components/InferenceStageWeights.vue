<script setup>
import { computed, ref, watch } from 'vue'
import { errorMessage, readStageWeights } from '../api'
import { stageLabels } from '../inferenceLabels'
import StageWeightPairs from './StageWeightPairs.vue'
import FormalWeightExperimentHistory from './FormalWeightExperimentHistory.vue'

const props = defineProps({
  job: { type: Object, required: true },
  stages: { type: Array, required: true },
})
const available = computed(() => Object.keys(stageLabels).filter(name =>
  props.stages.includes(name) && (name !== 'S2' || props.job.mode === 'rdfs-with-custom-rules')))
const stage = ref(available.value[0])
const result = ref(null)
const loading = ref(false)
const error = ref('')
const coverageLabel = { complete: '涵蓋完整', not_generated: '尚未生成', unknown: '涵蓋狀態未知' }
const hasWeight = computed(() => result.value?.pairs.some(pair => pair.total_weight > 0))

watch(stage, async (name, _, onCleanup) => {
  if (!name) return
  let current = true
  onCleanup(() => { current = false })
  loading.value = true
  error.value = ''
  try {
    const saved = await readStageWeights(props.job.dataset_id, props.job.id, name)
    if (current) result.value = saved
  } catch (failure) {
    if (current) error.value = errorMessage(failure)
  } finally {
    if (current) loading.value = false
  }
}, { immediate: true })
</script>

<template>
  <section class="stage-weights" aria-label="單一推理階段的正式權重" :aria-busy="loading">
    <h3>單一推理階段的正式權重</h3>
    <el-radio-group v-if="available.length" v-model="stage" aria-label="正式權重階段">
      <el-radio-button v-for="name in available" :key="name" :value="name">
        {{ stageLabels[name] }}
      </el-radio-button>
    </el-radio-group>
    <p v-else>此工作沒有可用的推理來源階段</p>
    <p v-if="loading" role="status">正在讀取階段權重</p>
    <el-alert v-if="error" :title="error" type="error" :closable="false" />
    <div v-if="result" v-show="!loading && !error" class="stage-output">
      <p class="version">權重版本 <code>{{ result.weight_profile.id }}</code></p>
      <section aria-label="逐類關係涵蓋">
        <h4>逐類關係涵蓋</h4>
        <p v-if="!result.coverage_complete" class="notice">結果涵蓋不完整</p>
        <ul class="coverage">
          <li v-for="(type, kind) in result.relation_types" :key="kind">
            <strong>{{ kind }} {{ type.label }}</strong>
            <span>設定權重 {{ result.weight_profile.weights[kind] }}</span>
            <span>{{ coverageLabel[result.coverage[kind]] }}</span>
          </li>
        </ul>
      </section>
      <details v-if="result.issues.length" :key="stage">
        <summary>資料問題（{{ result.issues.length }} 筆）</summary>
        <ul>
          <li v-for="(issue, index) in result.issues" :key="index">
            <strong>{{ issue.affects.join('、') }}</strong> {{ issue.message }}
            <code>{{ issue.subject }} {{ issue.predicate }} {{ issue.object }}</code>
          </li>
        </ul>
      </details>
      <p v-else class="notice">無資料問題</p>
      <p v-if="!hasWeight" class="notice">本階段無可計權重的事實</p>
      <StageWeightPairs :result="result" />
      <FormalWeightExperimentHistory :job="job" :stages="[stage]" :current-result="result" />
    </div>
  </section>
</template>

<style scoped>
.stage-weights {
  display: grid; gap: .75rem; margin-block: 1rem; padding: clamp(.75rem, 2vw, 1rem);
  border: 1px solid var(--line); border-radius: 9px; background: var(--surface);
  overflow-wrap: anywhere;
}
.stage-weights h3, .stage-weights h4, .stage-weights p { margin: 0; }
.stage-weights :deep(.el-radio-group) { row-gap: .4rem; }
.stage-output { display: grid; gap: .75rem; min-width: 0; }
.coverage {
  display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 9.5rem), 1fr));
  gap: .45rem; margin: .45rem 0 0; padding: 0; list-style: none;
}
.coverage li { display: grid; gap: .15rem; border: 1px solid var(--line); padding: .5rem; border-radius: 6px; }
.coverage span, .version, .notice { color: var(--muted); font-size: var(--text-sm); }
summary { cursor: pointer; width: fit-content; }
details li code { display: block; }
</style>
