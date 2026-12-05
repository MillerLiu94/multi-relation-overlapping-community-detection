<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Files, Fold, Expand, Plus, Refresh } from '@element-plus/icons-vue'
import logo from './assets/research-logo.webp'
import GenerationForm from './components/GenerationForm.vue'
import DatasetLibrary from './components/DatasetLibrary.vue'
import DatasetBrowser from './components/DatasetBrowser.vue'
import InferencePanel from './components/InferencePanel.vue'
import { errorMessage } from './api'
import { useDatasets } from './stores/datasets'
import './workspace.css'

const datasets = useDatasets()
const loading = ref(false)
const deleting = ref(false)
const selectedDatasetIds = ref([])
const desktop = window.matchMedia('(min-width: 761px)')
const libraryVisible = ref(desktop.matches)
const generatorVisible = ref(false)
const loadError = ref('')

async function refresh() {
  loading.value = true
  loadError.value = ''
  try {
    await datasets.refresh()
    const current = datasets.items.find(item => item.id === datasets.selected)
    if (!current) {
      datasets.selected = null
      datasets.detail = datasets.tables = datasets.graph = null
    }
    const next = current || datasets.items[0]
    if (!datasets.detail && next) await open(next.id)
  } catch (error) { loadError.value = errorMessage(error) }
  finally { loading.value = false }
}

async function open(id) {
  loading.value = true
  loadError.value = ''
  datasets.detail = datasets.tables = datasets.graph = null
  try { await datasets.open(id) }
  catch (error) { loadError.value = errorMessage(error) }
  finally { loading.value = false }
}

function selectDataset(id) {
  if (!desktop.matches) libraryVisible.value = false
  return open(id)
}

async function created(item) {
  generatorVisible.value = false
  loading.value = true
  try {
    await datasets.refresh()
  } catch (error) {
    ElMessage.error(errorMessage(error))
  }
  await open(item.id)
}

async function deleteSelected(ids) {
  if (deleting.value) return
  deleting.value = true
  try {
    const { deleted, failed } = await datasets.deleteMany(ids)
    selectedDatasetIds.value = selectedDatasetIds.value.filter(id => !deleted.includes(id))
    if (deleted.includes(datasets.selected)) {
      datasets.selected = null
      datasets.detail = datasets.tables = datasets.graph = null
      if (datasets.items.length) await open(datasets.items[0].id)
    }
    if (deleted.length) ElMessage.success(`已刪除 ${deleted.length} 個資料集`)
    if (failed.length) ElMessage.error(`有 ${failed.length} 個資料集刪除失敗`)
  } catch (error) { ElMessage.error(errorMessage(error)) }
  finally { deleting.value = false }
}

onMounted(refresh)
</script>

<template>
  <header class="workbench-header">
    <div class="workbench-bar">
      <img class="research-logo" :src="logo" alt="多元關係之重疊社群發現" width="1914" height="822">
      <div class="workbench-actions">
        <el-button :icon="libraryVisible ? Fold : Expand" :aria-expanded="libraryVisible"
          aria-controls="dataset-library" @click="libraryVisible = !libraryVisible">資料集庫</el-button>
        <el-button type="primary" :icon="Plus" :disabled="loading || deleting"
          @click="generatorVisible = true">建立資料集</el-button>
      </div>
    </div>
  </header>

  <div class="app-shell">
    <div class="workspace" :class="{ 'workspace-expanded': libraryVisible }">
      <aside v-show="libraryVisible" id="dataset-library" aria-label="資料集庫">
        <DatasetLibrary :items="datasets.items" :active-id="datasets.selected"
          v-model:selected-ids="selectedDatasetIds" :loading="loading" :deleting="deleting"
          @refresh="refresh" @open="selectDataset" @remove-selected="deleteSelected" />
      </aside>

      <main class="content" v-loading="loading" :aria-busy="loading">
        <div v-if="loadError" class="workspace-error">
          <el-alert :title="loadError" type="error" :closable="false" show-icon />
          <el-button :icon="Refresh" @click="refresh">重新載入</el-button>
          <InferencePanel v-if="datasets.selected" :key="datasets.selected" :id="datasets.selected" />
        </div>
        <DatasetBrowser v-if="datasets.detail && datasets.tables && datasets.graph"
          :key="datasets.detail.id" :dataset="datasets.detail" :tables="datasets.tables" :graph="datasets.graph" />
        <div v-else class="empty-workspace">
          <el-empty v-if="!loading && !loadError" :image-size="76">
            <template #image><el-icon :size="36" aria-hidden="true"><Files /></el-icon></template>
            <template #description>
              <h1>尚未建立資料集</h1>
              <p>建立資料集後，即可在這裡瀏覽資料與分析結果。</p>
            </template>
          </el-empty>
        </div>
      </main>
    </div>
  </div>

  <el-drawer v-model="generatorVisible" title="建立資料集" size="min(560px, 100vw)" class="generator-drawer">
    <GenerationForm @created="created" />
  </el-drawer>
</template>
