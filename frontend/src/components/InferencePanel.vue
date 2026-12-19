<script setup>
import { computed, ref, watch } from 'vue'
import { useResearchFlowStore } from '../stores/researchFlow.js'
import SectionHeader from './SectionHeader.vue'
import InferenceRunForm from './InferenceRunForm.vue'
import InferenceJobBar from './InferenceJobBar.vue'
import InferenceResult from './InferenceResult.vue'
import InferenceStageWeights from './InferenceStageWeights.vue'
import InferenceStageWeightComparison from './InferenceStageWeightComparison.vue'
import './inference-panel.css'

defineProps({
  id: { type: String, required: true },
  entities: { type: Array, default: () => [] },
})
const flow = useResearchFlowStore()
const jobs = computed(() => flow.inferenceJobs)
const selected = computed({
  get: () => flow.selectedInferenceJobId,
  set: value => { flow.selectInferenceJob(value) },
})
const selectedJob = computed(() => flow.selectedInferenceJob)
const result = computed(() => flow.inferenceResult)
const error = computed(() => flow.errors.inference || flow.errors.inferenceResult)
const formOpen = ref(false)
const weightsOpen = ref(false)
const comparisonOpen = ref(false)
const replaying = ref(false)

async function refreshJobs() {
  await flow.refreshInferenceJobs()
}

async function cancelSelectedJob() {
  try { await flow.cancelInferenceJob() }
  catch { /* store 已記錄錯誤 */ }
}

async function replaySelectedJob() {
  replaying.value = true
  try { await flow.replayInferenceJob() }
  catch { /* store 已記錄錯誤 */ }
  finally { replaying.value = false }
}

function onSubmitted() {
  formOpen.value = false
}

watch(() => flow.selectedInferenceJobId, () => {
  weightsOpen.value = false
  comparisonOpen.value = false
})
</script>

<template>
  <section aria-label="RDFS 推論" class="inference-panel">
    <SectionHeader title="RDFS 推論"
      description="依目前資料版本與 Schema 執行 RDFS 推論，產生新增事實與推論閉包；可獨立進行，不需要先做資料檢查。">
      <template #actions>
        <el-button type="primary" @click="formOpen = true">開始新推論</el-button>
      </template>
    </SectionHeader>
    <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon />
    <InferenceRunForm v-model:open="formOpen" :id="id" @submitted="onSubmitted" />
    <InferenceJobBar v-model:selected="selected" :jobs="jobs" :selected-job="selectedJob"
      :replaying="replaying" @refresh="refreshJobs" @cancel="cancelSelectedJob"
      @replay="replaySelectedJob" />
    <InferenceResult v-if="result" :key="selected" :job="selectedJob" :result="result"
      :entities="entities" />
    <section v-if="result" class="inference-block advanced-analysis" aria-label="進階分析">
      <h3 class="block-title">進階分析</h3>
      <p class="advanced-hint">正式權重與並排比較，依<span class="nowrap">目前</span>工作的推論階段計算。</p>
      <div class="analysis-actions">
        <el-button text :aria-expanded="weightsOpen" @click="weightsOpen = !weightsOpen">
          {{ weightsOpen ? '收合正式權重' : '查看正式權重' }}
        </el-button>
        <el-button text :aria-expanded="comparisonOpen"
          @click="comparisonOpen = !comparisonOpen; weightsOpen = false">
          {{ comparisonOpen ? '收合並排比較' : '並排比較正式權重' }}
        </el-button>
      </div>
      <InferenceStageWeights v-if="weightsOpen" :job="selectedJob" :stages="Object.keys(result.stages)" />
      <InferenceStageWeightComparison v-if="comparisonOpen" :job="selectedJob"
        :stages="Object.keys(result.stages)" />
    </section>
  </section>
</template>

<style scoped>
.advanced-hint { margin: 0; color: var(--muted); font-size: var(--text-sm); text-wrap: balance; }
.advanced-hint .nowrap { white-space: nowrap; }
.analysis-actions { display: flex; gap: var(--space-2); flex-wrap: wrap; }
.analysis-actions .el-button + .el-button { margin-left: 0; }
</style>
