<script setup>
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { CircleCheck, Refresh, Warning } from '@element-plus/icons-vue'
import { useResearchFlowStore } from '../stores/researchFlow.js'
import SectionHeader from './SectionHeader.vue'
import './validation-panel.css'

defineProps({ id: { type: String, required: true } })
const emit = defineEmits(['navigate'])
const flow = useResearchFlowStore()
const selectedId = ref('')
const busy = ref(false)
const data = computed(() => flow.validation)
const error = computed(() => flow.errors.validation)
const selected = computed(() => data.value?.history.find(item => item.id === selectedId.value))
const grouped = computed(() => {
  const groups = {}
  for (const issue of selected.value?.issues || []) {
    const key = `${issue.severity}:${issue.code}`
    ;(groups[key] ||= []).push(issue)
  }
  return Object.values(groups).sort((a, b) => (a[0].severity === 'error' ? -1 : 1) - (b[0].severity === 'error' ? -1 : 1))
})
const counts = computed(() => ({
  errors: selected.value?.issues.filter(item => item.severity === 'error').length || 0,
  warnings: selected.value?.issues.filter(item => item.severity === 'warning').length || 0,
}))
const fieldNames = { entity: '物件', kind: '類型', predicate: '關係或屬性', value: '值', expected: '預期值', source: '起點', target: '終點', required_role: '必要身分', other_types: '其他類型' }
const location = issue => Object.entries(issue).filter(([key]) => fieldNames[key])
const formatDate = value => new Date(value).toLocaleString('zh-TW')

watch(() => [flow.validation?.current_version, flow.validation?.latest?.id], () => {
  if (flow.validation) selectedId.value = flow.validation.latest?.id || ''
}, { immediate: true })

async function refreshOnFocus() {
  const ok = await flow.refreshValidation()
  if (ok && flow.validation?.latest) selectedId.value = flow.validation.latest.id
}

async function run() {
  busy.value = true
  try { await flow.validate() }
  catch { /* store 已記錄錯誤 */ }
  finally { busy.value = false }
}

onMounted(() => window.addEventListener('focus', refreshOnFocus))
onUnmounted(() => window.removeEventListener('focus', refreshOnFocus))
</script>

<template>
  <section class="validation-panel">
    <SectionHeader title="資料檢查" description="檢查目前資料版本的內容與六張二元表，通過後才能建立初始概念格。">
      <template #status>
        <el-tag v-if="error" type="danger" size="small" effect="light">讀取失敗</el-tag>
        <el-tag v-else-if="data" :type="!data.latest ? 'info' : data.latest.passed ? 'success' : 'danger'" size="small" effect="light">{{ !data.latest ? '尚未檢查' : data.latest.passed ? '已通過' : '未通過' }}</el-tag>
      </template>
      <template #actions>
        <el-button type="primary" :icon="Refresh" :loading="busy" @click="run">重新檢查資料</el-button>
      </template>
    </SectionHeader>
    <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon role="alert" />
    <template v-if="data">
      <div class="validation-meta filters">
        <div class="version-info field"><span class="field-label validation-label">目前資料版本</span><code>{{ data.current_version }}</code></div>
        <div v-if="data.history.length" class="history-select field">
          <label class="field-label validation-label" for="validation-history">檢查紀錄</label>
          <el-select id="validation-history" v-model="selectedId" aria-label="檢查紀錄" placeholder="選擇檢查紀錄">
            <el-option v-for="result in data.history" :key="result.id" :value="result.id" :label="`${formatDate(result.created_at)} · ${result.version.slice(0, 12)} · ${result.passed ? '通過' : '未通過'}`" />
          </el-select>
        </div>
      </div>
      <el-alert v-if="!data.latest" class="validation-notice" title="目前版本尚未檢查" description="請執行資料檢查，以取得目前版本的結果。" type="info" :closable="false" show-icon />
      <div v-if="selected" class="validation-result" aria-live="polite">
        <div class="result-heading">
          <div class="result-title">
            <el-icon :class="selected.passed ? 'status-success' : 'status-error'" :size="22" aria-hidden="true"><CircleCheck v-if="selected.passed" /><Warning v-else /></el-icon>
            <div><strong>{{ selected.passed ? '通過檢查' : '未通過檢查' }}</strong><span>{{ formatDate(selected.created_at) }}</span></div>
          </div>
          <el-tag :type="selected.version === data.current_version ? 'success' : 'info'" effect="light" round>{{ selected.version === data.current_version ? '目前版本' : '舊版本' }}</el-tag>
        </div>
        <div class="result-version"><span>檢查版本</span><code>{{ selected.version }}</code></div>
        <div class="result-counts"><span>錯誤 <strong>{{ counts.errors }}</strong></span><span>警告 <strong>{{ counts.warnings }}</strong></span><span v-if="selected.incomplete.length">未完成 <strong>{{ selected.incomplete.length }}</strong></span></div>
        <el-alert v-if="selected.incomplete.length" class="validation-notice" :title="`未完成的檢查：${selected.incomplete.join('、')}`" type="warning" :closable="false" show-icon />
        <el-collapse v-if="grouped.length" class="issues-list">
          <el-collapse-item v-for="group in grouped" :key="group[0].severity + group[0].code" :name="group[0].severity + group[0].code">
            <template #title><span class="issue-heading"><el-tag :type="group[0].severity === 'error' ? 'danger' : 'warning'" size="small" effect="light">{{ group[0].severity === 'error' ? '錯誤' : '警告' }}</el-tag><strong>{{ group[0].message }}</strong><span>{{ group.length }} 項</span></span></template>
            <div v-for="(issue, index) in group" :key="index" class="issue-detail kv-list">
              <div v-for="[key, value] in location(issue)" :key="key"><span>{{ fieldNames[key] }}</span><code>{{ Array.isArray(value) ? value.join('、') : value }}</code></div>
              <p v-if="!location(issue).length">{{ issue.message }}</p>
            </div>
          </el-collapse-item>
        </el-collapse>
        <p v-else class="no-issues">沒有發現錯誤或警告。</p>
        <div v-if="selected.passed && selected.version === data.current_version" class="validation-next">
          <p>已通過，可建立初始概念格。</p>
          <el-button type="primary" @click="emit('navigate', 'lattice')">前往初始概念格</el-button>
        </div>
      </div>
    </template>
  </section>
</template>
