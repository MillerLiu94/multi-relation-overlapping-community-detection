<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { cancelInferenceJob, errorMessage, readHistory, readInferenceJobs,
  readInferenceResult, readInferenceSchemas, replayInferenceJob, startInferenceJob } from '../api'
import SectionHeader from './SectionHeader.vue'
import InferenceResult from './InferenceResult.vue'
import InferenceStageWeights from './InferenceStageWeights.vue'
import InferenceStageWeightComparison from './InferenceStageWeightComparison.vue'

const props = defineProps({ id: { type: String, required: true } })
const versions = ref([])
const version = ref('')
const mode = ref('standard-rdfs')
const schemas = ref([])
const schemaIndex = ref(null)
const jobs = ref([])
const selected = ref('')
const selectedJob = computed(() => jobs.value.find(job => job.id === selected.value))
const completedId = computed(() => selectedJob.value?.status === 'completed' ? selected.value : '')
const result = ref(null)
const weightsOpen = ref(false)
const comparisonOpen = ref(false)
const error = ref('')
const loading = ref(false)
const submitting = ref(false)
const replaying = ref(false)
const statusLabels = { waiting: '等待中', running: '執行中', completed: '已完成',
  cancelled: '已取消', failed: '失敗' }
const modeLabels = { 'standard-rdfs': '標準 RDFS', 'rdfs-with-custom-rules': 'RDFS 加自訂規則' }
let timer
let active = true
let refreshVersion = 0

async function refreshJobs() {
  const request = ++refreshVersion
  clearTimeout(timer)
  try {
    const records = await readInferenceJobs(props.id)
    if (!active || request !== refreshVersion) return
    jobs.value = records
    if (!selected.value) selected.value = records[0]?.id ?? ''
    if (records.some(job => ['waiting', 'running'].includes(job.status))) {
      timer = setTimeout(refreshJobs, 1000)
    }
  } catch (failure) {
    if (active && request === refreshVersion) error.value = errorMessage(failure)
  }
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    const [history, options] = await Promise.all([readHistory(props.id), readInferenceSchemas()])
    versions.value = history.versions
    version.value = history.versions.includes(history.current_version) ? history.current_version : ''
    schemas.value = options
    schemaIndex.value = options.length ? 0 : null
    await refreshJobs()
  } catch (failure) { error.value = errorMessage(failure) }
  finally { loading.value = false }
}

async function submit() {
  submitting.value = true
  error.value = ''
  const schema = schemas.value[schemaIndex.value]
  try {
    const job = await startInferenceJob(props.id, {
      data_version: version.value, schema_id: schema.id, schema_version: schema.version,
      mode: mode.value,
    })
    selected.value = job.id
    await refreshJobs()
  } catch (failure) { error.value = errorMessage(failure) }
  finally { submitting.value = false }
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

onMounted(load)
onUnmounted(() => {
  active = false
  clearTimeout(timer)
})
</script>

<template>
  <section aria-label="RDFS 推論" class="inference-panel">
    <SectionHeader title="RDFS 推論">
      <template #description>資料集 <code>{{ id }}</code></template>
    </SectionHeader>
    <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon />
    <el-form label-position="top" @submit.prevent="submit">
      <el-form-item label="資料集版本">
        <el-select v-model="version" aria-label="資料集版本" :loading="loading" placeholder="選擇資料集版本">
          <el-option v-for="item in versions" :key="item" :value="item" :label="item" />
        </el-select>
      </el-form-item>
      <el-form-item label="Schema ID／版本">
        <el-select v-model="schemaIndex" aria-label="Schema ID／版本" :loading="loading" placeholder="選擇 Schema">
          <el-option v-for="(schema, index) in schemas" :key="`${schema.id}/${schema.version}`"
            :value="index" :label="`${schema.id} / ${schema.version}`" />
        </el-select>
      </el-form-item>
      <el-form-item label="推論模式">
        <el-select v-model="mode" aria-label="推論模式">
          <el-option value="standard-rdfs" label="僅標準 RDFS" />
          <el-option value="rdfs-with-custom-rules" label="RDFS 加自訂規則" />
        </el-select>
      </el-form-item>
      <el-button type="primary" native-type="submit" :loading="submitting"
        :disabled="!version || schemaIndex === null">
        {{ mode === 'standard-rdfs' ? '送出標準 RDFS 工作' : '送出 RDFS 加自訂規則工作' }}
      </el-button>
    </el-form>

    <h3>推論工作</h3>
    <el-button @click="refreshJobs">重新整理工作</el-button>
    <el-select v-if="jobs.length" v-model="selected" aria-label="推論工作" class="job-select">
      <el-option v-for="job in jobs" :key="job.id" :value="job.id"
        :label="`${new Date(job.created_at).toLocaleString()} · ${modeLabels[job.mode]} · ${job.id.slice(0, 8)} · ${statusLabels[job.status]}`" />
    </el-select>
    <p v-if="selectedJob" role="status">
      {{ statusLabels[selectedJob.status] }} {{ selectedJob.reason }}
    </p>
    <el-button v-if="['waiting', 'running'].includes(selectedJob?.status)"
      :disabled="selectedJob.cancellation_requested" @click="cancelSelectedJob">
      {{ selectedJob.cancellation_requested ? '正在取消…' : '取消工作' }}
    </el-button>
    <el-button v-if="selectedJob?.status === 'completed'" :loading="replaying"
      @click="replaySelectedJob">重跑此工作</el-button>
    <el-button v-if="result" :aria-expanded="weightsOpen" @click="weightsOpen = !weightsOpen">
      {{ weightsOpen ? '收合正式權重' : '查看正式權重' }}
    </el-button>
    <el-button v-if="result" :aria-expanded="comparisonOpen"
      @click="comparisonOpen = !comparisonOpen; weightsOpen = false">
      {{ comparisonOpen ? '收合並排比較' : '並排比較正式權重' }}
    </el-button>
    <InferenceStageWeights v-if="weightsOpen && result"
      :job="selectedJob" :stages="Object.keys(result.stages)" />
    <InferenceStageWeightComparison v-if="comparisonOpen && result"
      :job="selectedJob" :stages="Object.keys(result.stages)" />
    <InferenceResult v-if="result" :key="selected" :job="selectedJob" :result="result" />
  </section>
</template>

<style scoped>
.inference-panel { overflow-wrap: anywhere; }
.inference-panel .el-select { width: min(100%, 44rem); }
.job-select { display: block; margin-block-start: 12px; }
</style>
