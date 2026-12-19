<script setup>
import { computed, ref, watch } from 'vue'
import { errorMessage, readStageWeights } from '../api'
import { stageLabels } from '../inferenceLabels'
import FormalWeightExperimentHistory from './FormalWeightExperimentHistory.vue'
import StageChip from './StageChip.vue'
import StageVersionInfo from './StageVersionInfo.vue'
import StageWeightPairs from './StageWeightPairs.vue'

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
const coverageText = value => coverageLabel[value] ?? '涵蓋狀態未知'
const coverageTone = value => value === 'complete' ? 'complete' : 'incomplete'
const hasWeight = computed(() => result.value?.pairs.some(pair => pair.total_weight > 0))
const versionEntries = computed(() => result.value ? [
  { name: '權重', label: '權重版本', value: result.value.weight_profile?.id ?? '', length: 19 },
] : [])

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
  <section class="stage-weights stack gap-3" aria-label="單一推論階段的正式權重" :aria-busy="loading">
    <header class="section-head">
      <h3>單一推論階段的正式權重</h3>
      <StageVersionInfo v-if="result" :entries="versionEntries" />
    </header>

    <div v-if="available.length" class="field" role="group" aria-labelledby="weight-stage-label">
      <div class="field-head">
        <span id="weight-stage-label" class="field-label">查看階段</span>
        <span class="field-hint">選擇一個階段</span>
      </div>
      <div class="stage-chips cluster">
        <StageChip v-for="name in available" :key="name" :stage="name" :label="stageLabels[name]"
          :selected="stage === name" @select="stage = $event" />
      </div>
    </div>
    <p v-else class="status-line">此工作沒有可用的推論來源階段</p>
    <p v-if="loading" class="status-line" role="status">正在讀取階段權重</p>
    <el-alert v-if="error" :title="error" type="error" :closable="false" />

    <div v-if="result" v-show="!loading && !error" class="stage-output stack gap-3">
      <section aria-label="逐類關係涵蓋" class="coverage-section stack gap-2">
        <h4 class="section-label">逐類關係涵蓋</h4>
        <dl class="coverage">
          <div v-for="(type, kind) in result.relation_types" :key="kind" class="coverage-row">
            <dt>
              <span>{{ kind }} {{ type.label }}</span>
              <small>設定權重 {{ result.weight_profile.weights[kind] }}</small>
            </dt>
            <dd :class="coverageTone(result.coverage[kind])">
              <span class="state-dot" aria-hidden="true"></span>{{ coverageText(result.coverage[kind]) }}
            </dd>
          </div>
        </dl>
        <p v-if="!result.coverage_complete" class="notice warning">結果涵蓋不完整</p>
      </section>

      <details v-if="result.issues.length" :key="stage" class="issues">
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
  margin-block: 0; padding: var(--space-4);
  border: 0; border-radius: 10px; background: var(--surface); overflow-wrap: anywhere;
}
@media (max-width: 620px) {
  .stage-weights { padding: var(--space-3); }
}
.section-head { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: .3rem 1rem; }
.section-head h3 { margin: 0; font-size: var(--text-base); line-height: 1.4; font-weight: 600; letter-spacing: .01em; }
.field-head .field-label { font-weight: 600; letter-spacing: .02em; }
.status-line { margin: 0; color: var(--muted); font-size: var(--text-sm); }
.section-label { margin: 0; color: var(--muted); font-size: var(--text-sm); font-weight: 600; }
.coverage {
  display: grid; margin: 0; padding: .3rem .8rem; border-radius: 8px;
  background: linear-gradient(180deg, #fff 0%, #fbfcfd 100%);
}
.coverage-row { display: flex; align-items: center; justify-content: space-between; gap: .75rem; padding-block: .32rem; }
.coverage-row + .coverage-row { border-top: 1px solid var(--line); }
.coverage dt { display: grid; gap: .05rem; font-size: var(--text-sm); font-weight: 500; }
.coverage dt small { color: var(--muted); font-size: var(--text-xs); font-weight: 400; }
.coverage dd { display: inline-flex; align-items: center; gap: .35rem; margin: 0; color: var(--muted); font-size: var(--text-xs); font-weight: 600; white-space: nowrap; }
.coverage dd.complete { color: var(--success); }
.coverage dd.incomplete { color: #7a5200; }
.state-dot { flex: none; width: 6px; height: 6px; border-radius: 50%; background: currentColor; }
.notice { margin: 0; color: var(--muted); font-size: var(--text-sm); }
.notice.warning { color: #7a5200; font-weight: 600; }
.issues summary { width: fit-content; cursor: pointer; color: var(--muted); font-size: var(--text-sm); }
.issues ul { margin: .35rem 0 0; padding-left: 1.15rem; font-size: var(--text-sm); }
.issues li code { display: block; margin-top: .1rem; }
</style>
