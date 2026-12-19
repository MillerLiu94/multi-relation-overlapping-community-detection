<script setup>
import { computed, ref, watch } from 'vue'
import { createFormalWeightExperiment, downloadFormalWeightExperiment,
  errorMessage, listFormalWeightExperiments, readFormalWeightExperiment } from '../api'

const props = defineProps({
  job: { type: Object, required: true },
  stages: { type: Array, required: true },
  people: { type: Array, default: () => [] },
  currentResult: { type: Object, default: null },
})
const records = ref([])
const saved = ref(null)
const loading = ref(false)
const saving = ref(false)
const error = ref('')
const formattedResult = computed(() => JSON.stringify(saved.value?.result ?? {}, null, 2))

async function refresh() {
  loading.value = true
  error.value = ''
  try { records.value = await listFormalWeightExperiments(props.job.dataset_id, props.job.id) }
  catch (failure) { error.value = errorMessage(failure) }
  finally { loading.value = false }
}

async function saveCurrent() {
  saving.value = true
  error.value = ''
  try {
    saved.value = await createFormalWeightExperiment(
      props.job.dataset_id, props.job.id, props.stages, props.people,
    )
    await refresh()
  } catch (failure) { error.value = errorMessage(failure) }
  finally { saving.value = false }
}

async function openSaved(id) {
  if (!id) return
  error.value = ''
  try { saved.value = await readFormalWeightExperiment(props.job.dataset_id, props.job.id, id) }
  catch (failure) { error.value = errorMessage(failure) }
}

async function downloadSaved() {
  try {
    const content = await downloadFormalWeightExperiment(
      props.job.dataset_id, props.job.id, saved.value.id,
    )
    const url = URL.createObjectURL(content)
    const link = document.createElement('a')
    link.href = url
    link.download = `formal-weight-experiment-${saved.value.id}.json`
    link.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  } catch (failure) { error.value = errorMessage(failure) }
}

watch(() => [props.job.dataset_id, props.job.id], () => {
  saved.value = null
  refresh()
}, { immediate: true })
</script>

<template>
  <section class="experiment-history" aria-label="已保存正式權重實驗">
    <header class="experiment-head">
      <h4>正式權重實驗紀錄</h4>
      <el-button :disabled="!currentResult" :loading="saving" @click="saveCurrent">
        儲存目前結果
      </el-button>
    </header>
    <div v-if="records.length" class="saved-records" aria-label="保存紀錄清單">
      <el-button v-for="item in records" :key="item.id" text @click="openSaved(item.id)">
        開啟 {{ item.config.stages.join('、') }} · {{ item.created_at }}
      </el-button>
    </div>
    <p v-if="loading" role="status">正在讀取保存紀錄</p>
    <el-alert v-if="error" :title="error" type="error" :closable="false" />
    <template v-if="saved">
      <p>保存階段 {{ saved.config.stages.join('、') }}；推論工作 <code>{{ saved.job_id }}</code>；
        資料版本 <code>{{ saved.config.data_version }}</code></p>
      <p>Schema {{ saved.config.schema_id }} / {{ saved.config.schema_version }}；
        規則版本 {{ saved.config.rule_version || '未使用自訂規則' }}；
        權重版本 <code>{{ saved.config.weight_version }}</code></p>
      <el-button @click="downloadSaved">下載此實驗 JSON</el-button>
      <details>
        <summary>查看保存的實際輸出 JSON</summary>
        <pre>{{ formattedResult }}</pre>
      </details>
    </template>
  </section>
</template>

<style scoped>
.experiment-history { display: grid; gap: .55rem; padding-top: .85rem; border-top: 1px solid var(--line); }
.experiment-head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: .5rem .75rem; }
.experiment-history h4 { margin: 0; color: var(--muted); font-size: var(--text-sm); font-weight: 600; }
.experiment-history p { margin: 0; }
.saved-records { display: flex; flex-wrap: wrap; gap: .25rem; }
pre { max-height: 28rem; overflow: auto; padding: .75rem; background: var(--surface); }
</style>
