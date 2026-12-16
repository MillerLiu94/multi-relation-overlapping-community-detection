<script setup>
import { ref, watch } from 'vue'
import { Refresh } from '@element-plus/icons-vue'
import { readHistory, readVersion, errorMessage } from '../api'
import LatticeResults from './LatticeResults.vue'
const props = defineProps({ id: { type: String, required: true } })
const history = ref(null), version = ref(''), snapshot = ref(null), resultId = ref(''), error = ref('')
async function load() {
  const id = props.id
  history.value = null; snapshot.value = null; version.value = ''; resultId.value = ''; error.value = ''
  try { const value = await readHistory(id); if (id === props.id) history.value = value }
  catch (e) { if (id === props.id) error.value = errorMessage(e) }
}
async function selectVersion(value) {
  snapshot.value = null
  if (!value) return
  const id = props.id
  try { const data = await readVersion(id, value); if (id === props.id && version.value === value) snapshot.value = data }
  catch (e) { if (id === props.id) error.value = errorMessage(e) }
}
watch(() => props.id, load, { immediate: true })
</script>
<template>
  <section class="history-panel">
    <div class="lattice-header">
      <h2>版本與結果歷史</h2>
      <el-button :icon="Refresh" @click="load">重新整理歷史</el-button>
    </div>
    <p class="section-description">查看資料集的版本、檢查紀錄與各項計算結果的歷史。</p>
    <el-alert v-if="error" :title="error" type="error" :closable="false" />
    <template v-if="history">
      <p>目前版本：<code>{{ history.current_version }}</code></p>
      <label for="history-version">查看資料版本</label>
      <el-select id="history-version" v-model="version" aria-label="查看資料版本" placeholder="選擇版本" @change="selectVersion">
        <el-option v-for="item in history.versions" :key="item" :value="item" :label="`${item} ${item === history.current_version ? '目前版本' : '舊版本'}`" />
      </el-select>
      <template v-if="snapshot"><p>{{ version === history.current_version ? '目前版本' : '舊版本' }}：<code>{{ version }}</code></p><el-button @click="version = ''; snapshot = null">收起資料版本</el-button><pre style="white-space: pre-wrap; overflow-wrap: anywhere; max-height: 24rem; overflow: auto">{{ snapshot.turtle }}</pre></template>
      <h3>檢查紀錄</h3>
      <el-collapse><el-collapse-item v-for="item in history.history" :key="item.id" :title="`${new Date(item.created_at).toLocaleString('zh-TW')} · ${item.version === history.current_version ? '目前版本' : '舊版本'} · ${item.passed ? '通過' : '未通過'}`" :name="item.id"><p>版本：<code>{{ item.version }}</code></p><pre style="white-space: pre-wrap; overflow-wrap: anywhere">{{ JSON.stringify({ issues: item.issues, incomplete: item.incomplete }, null, 2) }}</pre></el-collapse-item></el-collapse>
      <h3>成功計算結果</h3>
      <el-select v-model="resultId" aria-label="選擇計算結果" placeholder="選擇計算結果">
        <el-option v-for="item in history.results" :key="item.id" :value="item.id" :label="`${new Date(item.created_at).toLocaleString('zh-TW')} · ${item.version.slice(0, 12)} · ${item.version === history.current_version ? '目前版本' : '舊版本'}`" />
      </el-select>
      <template v-for="item in history.results" :key="item.id"><div v-if="item.id === resultId"><el-tag :type="item.version === history.current_version ? 'success' : 'warning'">{{ item.version === history.current_version ? '目前版本' : '舊版本結果' }}</el-tag><p>資料版本：<code>{{ item.version }}</code> · {{ new Date(item.created_at).toLocaleString('zh-TW') }}</p><LatticeResults :result="item" /></div></template>
    </template>
  </section>
</template>

<style scoped>
.lattice-header { flex-wrap: wrap; }
.history-panel code { overflow-wrap: anywhere; }
.history-panel .el-select { display: block; max-width: 28rem; margin-top: 8px; }
.history-panel .el-alert { margin-top: 16px; }
</style>
