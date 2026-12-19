<script setup>
import { ref, watch } from 'vue'
import { errorMessage, readHistory, readInferenceSchemas } from '../api'
import { shortVersion } from '../inferenceLabels'
import { useResearchFlowStore } from '../stores/researchFlow.js'

const props = defineProps({ id: { type: String, required: true }, open: Boolean })
const emit = defineEmits(['update:open', 'submitted'])

const flow = useResearchFlowStore()

const versions = ref([])
const currentVersion = ref('')
const version = ref('')
const schemas = ref([])
const schemaIndex = ref(null)
const mode = ref('standard-rdfs')
const loading = ref(false)
const submitting = ref(false)
const error = ref('')
let request = 0

const modeHints = {
  'standard-rdfs': '只套用 Schema 的 RDFS 公理。',
  'rdfs-with-custom-rules': '先套用 R1、R2 自訂規則，再跑一次 RDFS。',
}

function versionLabel(item) {
  return shortVersion(item) + (item === currentVersion.value ? '（目前版本）' : '')
}

async function load() {
  const current = ++request
  loading.value = true
  error.value = ''
  try {
    const [history, options] = await Promise.all([readHistory(props.id), readInferenceSchemas()])
    if (current !== request) return
    versions.value = history.versions
    currentVersion.value = history.current_version
    version.value = history.versions.includes(history.current_version)
      ? history.current_version : (history.versions[0] ?? '')
    schemas.value = options
    schemaIndex.value = options.length ? 0 : null
  } catch (failure) {
    if (current === request) error.value = errorMessage(failure)
  } finally {
    if (current === request) loading.value = false
  }
}

async function submit() {
  const schema = schemas.value[schemaIndex.value]
  if (!version.value || !schema) return
  submitting.value = true
  error.value = ''
  try {
    const job = await flow.submitInference({
      data_version: version.value, schema_id: schema.id, schema_version: schema.version,
      mode: mode.value,
    })
    emit('submitted', job)
    emit('update:open', false)
  } catch (failure) {
    error.value = errorMessage(failure)
  } finally {
    submitting.value = false
  }
}

watch(() => props.open, open => { if (open) load() })
</script>

<template>
  <el-drawer :model-value="open" title="開始新推論" size="min(560px, 100vw)"
    class="inference-drawer" :close-on-click-modal="false"
    @update:model-value="value => $emit('update:open', value)">
    <p class="drawer-intro">選擇資料版本、Schema 與模式，送出後會在背景執行推論。</p>
    <el-form label-position="top" @submit.prevent="submit">
      <el-form-item label="資料集版本">
        <el-select v-model="version" aria-label="資料集版本" :loading="loading"
          placeholder="選擇資料集版本">
          <el-option v-for="item in versions" :key="item" :value="item" :label="versionLabel(item)" />
        </el-select>
        <details v-if="version" class="version-details">
          <summary>完整版本</summary>
          <code>{{ version }}</code>
        </details>
      </el-form-item>
      <el-form-item label="Schema ID／版本">
        <el-select v-model="schemaIndex" aria-label="Schema ID／版本" :loading="loading"
          placeholder="選擇 Schema">
          <el-option v-for="(schema, index) in schemas" :key="`${schema.id}/${schema.version}`"
            :value="index" :label="`${schema.id} / ${schema.version}`" />
        </el-select>
      </el-form-item>
      <el-form-item label="推論模式">
        <el-select v-model="mode" aria-label="推論模式">
          <el-option value="standard-rdfs" label="僅標準 RDFS" />
          <el-option value="rdfs-with-custom-rules" label="RDFS 加自訂規則" />
        </el-select>
        <p class="field-hint">{{ modeHints[mode] }}</p>
      </el-form-item>
      <p v-if="loading" role="status" class="field-hint">正在載入版本與 Schema</p>
      <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon />
      <el-button type="primary" native-type="submit" :loading="submitting"
        :disabled="loading || !version || schemaIndex === null">
        {{ mode === 'standard-rdfs' ? '送出標準 RDFS 工作' : '送出 RDFS 加自訂規則工作' }}
      </el-button>
    </el-form>
  </el-drawer>
</template>

<style scoped>
.drawer-intro { margin: 0 0 16px; color: var(--muted); font-size: var(--text-sm); }
.field-hint { margin: -8px 0 12px; color: var(--muted); font-size: var(--text-sm); }
.version-details { margin-top: -8px; color: var(--muted); font-size: var(--text-sm); }
.version-details summary { cursor: pointer; width: fit-content; }
.version-details code { overflow-wrap: anywhere; }
.inference-drawer .el-select { width: 100%; }
</style>
