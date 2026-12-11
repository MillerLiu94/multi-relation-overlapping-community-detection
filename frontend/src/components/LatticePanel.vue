<script setup>
import { ref, watch, onUnmounted } from 'vue'
import { createLattices, readLattices, readValidations, readJobs, cancelJob, errorMessage } from '../api'
import SectionHeader from './SectionHeader.vue'
import './lattice-panel.css'
import LatticeResults from './LatticeResults.vue'
const props = defineProps({ id: { type: String, required: true } })
const result = ref(null), error = ref(''), busy = ref(false)
const currentVersion = ref(''), job = ref(null)
let timer
const stages = { waiting: '等待中', checking: '準備資料', people: '計算人物概念格', courses: '計算課程概念格', communities: '計算社團概念格', completed: '完成', cancelled: '已取消', failed: '失敗', interrupted: '中斷', stopped: '超過計算上限而停止' }
async function load() {
  result.value = null; error.value = ''
  const id = props.id
  try { const [value, validation, jobs] = await Promise.all([readLattices(id), readValidations(id), readJobs(id)]); if (props.id === id) { result.value = value; currentVersion.value = validation.current_version; job.value = jobs[0] || null } } catch (e) { if (props.id === id) error.value = errorMessage(e) }
}
async function refresh() {
  const id = props.id
  try {
    const jobs = await readJobs(id)
    if (id !== props.id) return
    const previous = job.value?.status
    job.value = jobs[0] || null
    if (job.value?.status === 'completed' && previous !== 'completed') {
      const [value, validation] = await Promise.all([readLattices(id), readValidations(id)])
      if (id === props.id) { result.value = value; currentVersion.value = validation.current_version }
    }
  } catch (e) { if (id === props.id) error.value = errorMessage(e) }
}
async function run() {
  const id = props.id
  busy.value = true; error.value = ''
  try { const value = await createLattices(id); if (props.id === id) job.value = value } catch (e) { if (props.id === id) error.value = errorMessage(e) }
  finally { busy.value = false }
}
async function cancel() {
  try { job.value = await cancelJob(props.id, job.value.id) } catch (e) { error.value = errorMessage(e) }
}
timer = setInterval(refresh, 1000)
onUnmounted(() => clearInterval(timer))
watch(() => props.id, load, { immediate: true })
</script>
<template>
  <section class="lattice-panel">
    <SectionHeader title="初始概念格" description="請先通過目前版本的資料檢查，再啟動計算。">
      <template #status>
        <el-tag v-if="error" type="danger" size="small" effect="light">讀取失敗</el-tag>
        <el-tag v-else-if="result" :type="result.version === currentVersion ? 'success' : 'warning'" size="small" effect="light">{{ result.version === currentVersion ? '已有結果' : '舊版本結果' }}</el-tag>
        <el-tag v-else type="info" size="small" effect="light">尚無結果</el-tag>
      </template>
      <template #actions>
        <el-button type="primary" :loading="busy" :disabled="['waiting', 'running'].includes(job?.status)" @click="run">建立初始概念格</el-button>
      </template>
    </SectionHeader>
    <div v-if="job" aria-live="polite">
      <p>工作狀態：{{ stages[job.stage] || job.stage }} · 建立時間：{{ new Date(job.created_at).toLocaleString('zh-TW') }}</p>
      <p v-if="job.started_at">開始時間：{{ new Date(job.started_at).toLocaleString('zh-TW') }}</p>
      <p v-if="job.finished_at">結束時間：{{ new Date(job.finished_at).toLocaleString('zh-TW') }}</p>
      <p v-if="job.reason">原因：{{ job.reason }}</p>
      <el-button v-if="['waiting', 'running'].includes(job.status)" @click="cancel">取消工作</el-button>
    </div>
    <el-alert v-if="error" :title="error" type="error" :closable="false" />
    <template v-if="result">
      <el-tag v-if="currentVersion && result.version !== currentVersion" type="warning">舊版本結果</el-tag>
      <p>資料版本：<code>{{ result.version }}</code> · {{ new Date(result.created_at).toLocaleString('zh-TW') }}</p>
      <LatticeResults :result="result" />
    </template>
  </section>
</template>


