<script setup>
import { computed, ref, watch, onUnmounted } from 'vue'
import { createLattices, readLattices, readValidations, readJobs, cancelJob, errorMessage } from '../api'
import SectionHeader from './SectionHeader.vue'
import './lattice-panel.css'
import LatticeResults from './LatticeResults.vue'
const props = defineProps({
  id: { type: String, required: true },
  entities: { type: Array, default: () => [] },
})
const emit = defineEmits(['changed', 'navigate'])
const result = ref(null), error = ref(''), busy = ref(false), loading = ref(false)
const currentVersion = ref(''), job = ref(null), validation = ref(null)
const validationPassed = computed(() => !!validation.value?.latest?.passed)
const jobActive = computed(() => ['waiting', 'running'].includes(job.value?.status))
let timer
let lastJobStatus = ''
let lastResultVersion = ''
const stages = { waiting: '等待中', checking: '準備資料', people: '計算人物概念格', courses: '計算課程概念格', communities: '計算社團概念格', completed: '完成', cancelled: '已取消', failed: '失敗', interrupted: '中斷', stopped: '超過計算上限而停止' }
function notifyChanged() {
  const status = job.value?.status || ''
  const version = result.value?.version || ''
  if (status === lastJobStatus && version === lastResultVersion) return
  lastJobStatus = status
  lastResultVersion = version
  emit('changed')
}
async function load() {
  result.value = null; validation.value = null; error.value = ''; loading.value = true
  const id = props.id
  try {
    const [value, checked, jobs] = await Promise.all([readLattices(id), readValidations(id), readJobs(id)])
    if (props.id === id) {
      result.value = value
      currentVersion.value = checked.current_version
      validation.value = checked
      job.value = jobs[0] || null
      notifyChanged()
    }
  } catch (e) { if (props.id === id) error.value = errorMessage(e) }
  finally { if (props.id === id) loading.value = false }
}
async function refresh() {
  const id = props.id
  try {
    const jobs = await readJobs(id)
    if (id !== props.id) return
    const previous = job.value?.status
    job.value = jobs[0] || null
    if (job.value?.status === 'completed' && previous !== 'completed') {
      const [value, checked] = await Promise.all([readLattices(id), readValidations(id)])
      if (id === props.id) {
        result.value = value
        currentVersion.value = checked.current_version
        validation.value = checked
      }
    }
    notifyChanged()
  } catch (e) { if (id === props.id) error.value = errorMessage(e) }
}
async function run() {
  const id = props.id
  busy.value = true; error.value = ''
  try { const value = await createLattices(id); if (props.id === id) { job.value = value; notifyChanged() } } catch (e) { if (props.id === id) error.value = errorMessage(e) }
  finally { busy.value = false }
}
async function cancel() {
  try { job.value = await cancelJob(props.id, job.value.id); notifyChanged() } catch (e) { error.value = errorMessage(e) }
}
timer = setInterval(refresh, 1000)
onUnmounted(() => clearInterval(timer))
watch(() => props.id, load, { immediate: true })
</script>
<template>
  <section class="lattice-panel">
    <SectionHeader title="初始概念格">
      <template #description>
        <span>依目前資料版本的三張形式脈絡（人物、課程、社團）建立概念格；需先通過資料檢查。</span>
        <span v-if="loading" class="lattice-check-note">正在確認目前版本的資料檢查結果。</span>
        <span v-else-if="!validation" class="lattice-check-note">目前無法確認資料檢查狀態，請稍後重新整理。</span>
        <span v-else-if="!validationPassed" class="lattice-check-note">目前版本尚未通過<button type="button" class="lattice-check-link" @click="$emit('navigate', 'validation')">資料檢查</button>，完成後才能建立。</span>
      </template>
      <template #status>
        <el-tag v-if="error" type="danger" size="small" effect="light">讀取失敗</el-tag>
        <el-tag v-else-if="result" :type="result.version === currentVersion ? 'success' : 'warning'" size="small" effect="light">{{ result.version === currentVersion ? '已有結果' : '舊版本結果' }}</el-tag>
        <el-tag v-else type="info" size="small" effect="light">尚無結果</el-tag>
      </template>
      <template #actions>
        <el-button :type="result ? 'default' : 'primary'" :loading="busy"
          :disabled="!validationPassed || jobActive" @click="run">{{ result ? '重新建立概念格' : '建立初始概念格' }}</el-button>
      </template>
    </SectionHeader>
    <div v-if="job && jobActive" class="lattice-job-live" aria-live="polite">
      <p>工作狀態：{{ stages[job.stage] || job.stage }} · 建立時間：{{ new Date(job.created_at).toLocaleString('zh-TW') }}</p>
      <p v-if="job.started_at">開始時間：{{ new Date(job.started_at).toLocaleString('zh-TW') }}</p>
      <p v-if="job.reason">原因：{{ job.reason }}</p>
      <el-button @click="cancel">取消工作</el-button>
    </div>
    <el-alert v-if="error" :title="error" type="error" :closable="false" />
    <template v-if="result">
      <LatticeResults :result="result" :entities="entities" />
      <details class="lattice-work-details">
        <summary>工作與版本資訊</summary>
        <p>資料版本：<code>{{ result.version }}</code> · {{ new Date(result.created_at).toLocaleString('zh-TW') }}</p>
        <div v-if="job">
          <p>工作狀態：{{ stages[job.stage] || job.stage }} · 建立時間：{{ new Date(job.created_at).toLocaleString('zh-TW') }}</p>
          <p v-if="job.started_at">開始時間：{{ new Date(job.started_at).toLocaleString('zh-TW') }}</p>
          <p v-if="job.finished_at">結束時間：{{ new Date(job.finished_at).toLocaleString('zh-TW') }}</p>
          <p v-if="job.reason">原因：{{ job.reason }}</p>
        </div>
      </details>
    </template>
    <div v-else-if="job" class="lattice-work-details" aria-live="polite">
      <p>工作狀態：{{ stages[job.stage] || job.stage }} · 建立時間：{{ new Date(job.created_at).toLocaleString('zh-TW') }}</p>
      <p v-if="job.started_at">開始時間：{{ new Date(job.started_at).toLocaleString('zh-TW') }}</p>
      <p v-if="job.finished_at">結束時間：{{ new Date(job.finished_at).toLocaleString('zh-TW') }}</p>
      <p v-if="job.reason">原因：{{ job.reason }}</p>
    </div>
  </section>
</template>

<style scoped>
.lattice-check-note { display: block; margin-top: 4px; }
.lattice-job-live { margin-block: 12px; padding: 10px 14px; border-radius: 10px; background: var(--accent-soft); }
.lattice-job-live p { margin: 2px 0; }
.lattice-work-details { margin-top: 16px; color: var(--muted); font-size: var(--text-sm); }
.lattice-work-details summary { cursor: pointer; color: var(--ink); font-weight: 600; }
.lattice-work-details p { margin: 6px 0; }
</style>
