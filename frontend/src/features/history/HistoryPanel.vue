<script setup>
import { computed, ref, watch } from 'vue'
import { Refresh } from '@element-plus/icons-vue'
import { readHistory, readVersion } from './api'
import { useLatestRequest } from '../../shared/request/useLatestRequest'

const props = defineProps({ id: { type: String, required: true } })
const version = ref('')
const historyRequest = useLatestRequest()
const snapshotRequest = useLatestRequest()
const history = historyRequest.data
const snapshot = snapshotRequest.data
const error = computed(() => snapshotRequest.error.value || historyRequest.error.value)

function load() {
  closeSnapshot()
  historyRequest.clear()
  return historyRequest.load(() => readHistory(props.id))
}

function closeSnapshot() {
  version.value = ''
  snapshotRequest.clear()
}

function selectVersion(value) {
  snapshotRequest.clear()
  if (value) return snapshotRequest.load(() => readVersion(props.id, value))
}

watch(() => props.id, load, { immediate: true })
</script>
<template>
  <section class="history-panel">
    <div class="history-header">
      <h2>版本與檢查歷史</h2>
      <el-button :icon="Refresh" @click="load">重新整理歷史</el-button>
    </div>
    <el-alert v-if="error" :title="error" type="error" :closable="false" />
    <template v-if="history">
      <p>目前版本：<code>{{ history.current_version }}</code></p>
      <label for="history-version">查看資料版本</label>
      <el-select id="history-version" v-model="version" aria-label="查看資料版本" placeholder="選擇版本" @change="selectVersion">
        <el-option v-for="item in history.versions" :key="item" :value="item" :label="`${item} ${item === history.current_version ? '目前版本' : '舊版本'}`" />
      </el-select>
      <template v-if="snapshot">
        <p>{{ version === history.current_version ? '目前版本' : '舊版本' }}：<code>{{ version }}</code></p>
        <el-button @click="closeSnapshot">收起資料版本</el-button>
        <pre class="snapshot-turtle">{{ snapshot.turtle }}</pre>
      </template>
      <h3>檢查紀錄</h3>
      <el-collapse><el-collapse-item v-for="item in history.history" :key="item.id" :title="`${new Date(item.created_at).toLocaleString('zh-TW')} · ${item.version === history.current_version ? '目前版本' : '舊版本'} · ${item.passed ? '通過' : '未通過'}`" :name="item.id"><p>版本：<code>{{ item.version }}</code></p><pre style="white-space: pre-wrap; overflow-wrap: anywhere">{{ JSON.stringify({ issues: item.issues, incomplete: item.incomplete }, null, 2) }}</pre></el-collapse-item></el-collapse>
    </template>
  </section>
</template>

<style scoped>
.history-header { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; }
.history-panel code { overflow-wrap: anywhere; }
.history-panel .el-select { display: block; max-width: 28rem; margin-top: 8px; }
.history-panel .el-alert { margin-top: 16px; }
.snapshot-turtle { white-space: pre-wrap; overflow-wrap: anywhere; max-height: 24rem; overflow: auto; }
</style>
