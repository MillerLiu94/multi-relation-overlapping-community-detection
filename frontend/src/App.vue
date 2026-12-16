<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Files, Plus, Refresh } from '@element-plus/icons-vue'
import logo from './assets/research-logo.webp'
import GenerationForm from './components/GenerationForm.vue'
import DatasetLibrary from './components/DatasetLibrary.vue'
import DatasetMenu from './components/DatasetMenu.vue'
import DatasetBrowser from './components/DatasetBrowser.vue'
import FlowProgress from './components/FlowProgress.vue'
import InferencePanel from './components/InferencePanel.vue'
import { errorMessage } from './api'
import { useDatasets } from './stores/datasets'
import './workspace.css'

const datasets = useDatasets()
const loading = ref(false)
const deleting = ref(false)
const selectedDatasetIds = ref([])
const managerVisible = ref(false)
const generatorVisible = ref(false)
const loadError = ref('')
const hasDataset = computed(() => Boolean(datasets.detail && datasets.tables && datasets.graph))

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
  return open(id)
}

function openFromManager(id) {
  managerVisible.value = false
  return selectDataset(id)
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
        <DatasetMenu :items="datasets.items" :active-id="datasets.selected" :loading="loading"
          @open="selectDataset" @refresh="refresh" @manage="managerVisible = true"
          @create="generatorVisible = true" />
      </div>
    </div>
  </header>

  <div class="app-shell">
    <main class="content" v-loading="loading" :aria-busy="loading">
      <FlowProgress v-if="!loading && !loadError && !hasDataset"
        :has-dataset="false" @create="generatorVisible = true" />
      <div v-if="loadError" class="workspace-error">
        <el-alert :title="loadError" type="error" :closable="false" show-icon />
        <el-button :icon="Refresh" @click="refresh">重新載入</el-button>
        <InferencePanel v-if="datasets.selected" :key="datasets.selected" :id="datasets.selected" />
      </div>
      <DatasetBrowser v-if="hasDataset"
        :key="datasets.detail.id" :dataset="datasets.detail" :tables="datasets.tables" :graph="datasets.graph" />
      <div v-else class="empty-workspace">
        <el-empty v-if="!loading && !loadError" :image-size="76">
          <template #image><el-icon :size="36" aria-hidden="true"><Files /></el-icon></template>
          <template #description>
            <h1>尚未建立資料集</h1>
            <p>建立第一份合成資料集後，就能依流程檢視資料、檢查資料，並選擇推論或建立初始概念格。</p>
            <el-button class="empty-create" type="primary" :icon="Plus"
              @click="generatorVisible = true">建立資料集</el-button>
          </template>
        </el-empty>
      </div>
    </main>
  </div>

  <el-dialog v-model="managerVisible" width="min(600px, 100vw)" class="dataset-manager-dialog"
    destroy-on-close @closed="selectedDatasetIds = []">
    <template #header>
      <div class="manager-head">
        <h2>資料集庫</h2>
        <el-button text :icon="Refresh" :disabled="loading || deleting" @click="refresh">重新整理</el-button>
      </div>
    </template>
    <DatasetLibrary compact manage-on-open :items="datasets.items" :active-id="datasets.selected"
      v-model:selected-ids="selectedDatasetIds" :loading="loading" :deleting="deleting"
      @refresh="refresh" @open="openFromManager" @remove-selected="deleteSelected" />
  </el-dialog>

  <el-drawer v-model="generatorVisible" title="建立資料集" size="min(560px, 100vw)" class="generator-drawer">
    <GenerationForm @created="created" />
  </el-drawer>
</template>
