<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { cancelInferenceJob, errorMessage, readInferenceJobs,
  readInferenceResult, replayInferenceJob } from '../api'
import { inferenceStatus } from '../flowStatus.js'
import SectionHeader from './SectionHeader.vue'
import InferenceRunForm from './InferenceRunForm.vue'
import InferenceJobBar from './InferenceJobBar.vue'
import InferenceResult from './InferenceResult.vue'
import InferenceStageWeights from './InferenceStageWeights.vue'
import InferenceStageWeightComparison from './InferenceStageWeightComparison.vue'

const props = defineProps({
  id: { type: String, required: true },
  entities: { type: Array, default: () => [] },
})
const emit = defineEmits(['changed'])
const jobs = ref([])
const selected = ref('')
const selectedJob = computed(() => jobs.value.find(job => job.id === selected.value))
const completedId = computed(() => selectedJob.value?.status === 'completed' ? selected.value : '')
const result = ref(null)
const formOpen = ref(false)
const weightsOpen = ref(false)
const comparisonOpen = ref(false)
const error = ref('')
const replaying = ref(false)
let timer
let active = true
let refreshVersion = 0
let lastSummary = ''

async function refreshJobs() {
  const request = ++refreshVersion
  clearTimeout(timer)
  try {
    const records = await readInferenceJobs(props.id)
    if (!active || request !== refreshVersion) return
    jobs.value = records
    if (!selected.value || !records.some(job => job.id === selected.value)) {
      selected.value = records[0]?.id ?? ''
    }
    const summary = inferenceStatus(records)
    if (summary !== lastSummary) {
      lastSummary = summary
      emit('changed')
    }
    if (records.some(job => ['waiting', 'running'].includes(job.status))) {
      timer = setTimeout(refreshJobs, 1000)
    }
  } catch (failure) {
    if (active && request === refreshVersion) error.value = errorMessage(failure)
  }
}

async function cancelSelectedJob() {
  error.value = ''
  try {
    await cancelInferenceJob(props.id, selected.value)
    await refreshJobs()
  } catch (failure) { error.value = errorMessage(failure) }
}

async function replaySelectedJob() {
  replaying.value = true
  error.value = ''
  try {
    const job = await replayInferenceJob(props.id, selected.value)
    selected.value = job.id
    await refreshJobs()
  } catch (failure) { error.value = errorMessage(failure) }
  finally { replaying.value = false }
}

function onSubmitted(job) {
  formOpen.value = false
  selected.value = job.id
  refreshJobs()
}

watch(completedId, async (id, _, onCleanup) => {
  result.value = null
  weightsOpen.value = false
  comparisonOpen.value = false
  if (!id) return
  let current = true
  onCleanup(() => { current = false })
  try {
    const saved = await readInferenceResult(props.id, id)
    if (current) result.value = saved
  } catch (failure) {
    if (current) error.value = errorMessage(failure)
  }
})

onMounted(refreshJobs)
onUnmounted(() => {
  active = false
  clearTimeout(timer)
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
    <section v-if="result" class="advanced-analysis" aria-label="進階分析">
      <h3>進階分析</h3>
      <p class="advanced-hint">正式權重與並排比較，依目前工作的推論階段計算。</p>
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
.inference-panel { overflow-wrap: anywhere; }
.advanced-analysis { margin-block: 20px 0; }
.advanced-analysis h3 { margin-top: 0; }
.advanced-hint { margin: 0 0 .5rem; color: var(--muted); font-size: var(--text-sm); }
.analysis-actions { display: flex; gap: .5rem; flex-wrap: wrap; margin-block: .5rem 1rem; }
.analysis-actions .el-button + .el-button { margin-left: 0; }
</style>
