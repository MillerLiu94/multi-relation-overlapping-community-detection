<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Files, Fold, Expand, Plus, Refresh } from '@element-plus/icons-vue'
import logo from './assets/research-logo.webp'
import { GenerationForm } from './features/generation/index.js'
import { DatasetLibrary, useDatasets } from './features/datasets/index.js'
import DatasetWorkspace from './app/workspace/DatasetWorkspace.vue'
import { InferencePanel } from './features/inference/index.js'
import './app/styles/workspace.css'

const datasets = useDatasets()
const desktop = window.matchMedia('(min-width: 761px)')
const libraryVisible = ref(desktop.matches)
const generatorVisible = ref(false)

function selectDataset(id) {
  if (!desktop.matches) libraryVisible.value = false
  return datasets.open(id)
}

async function created(item) {
  generatorVisible.value = false
  const refreshError = await datasets.openCreated(item.id)
  if (refreshError) ElMessage.error(refreshError)
}

onMounted(datasets.refresh)
</script>

<template>
  <header class="workbench-header">
    <div class="workbench-bar">
      <img class="research-logo" :src="logo" alt="多元關係之重疊社群發現" width="1914" height="822">
      <div class="workbench-actions">
        <el-button :icon="libraryVisible ? Fold : Expand" :aria-expanded="libraryVisible"
          aria-controls="dataset-library" @click="libraryVisible = !libraryVisible">資料集庫</el-button>
        <el-button type="primary" :icon="Plus" :disabled="datasets.loading"
          @click="generatorVisible = true">建立資料集</el-button>
      </div>
    </div>
  </header>

  <div class="app-shell">
    <div class="workspace" :class="{ 'workspace-expanded': libraryVisible }">
      <aside v-show="libraryVisible" id="dataset-library" aria-label="資料集庫">
        <DatasetLibrary :items="datasets.items" :active-id="datasets.selected"
          :loading="datasets.loading" @refresh="datasets.refresh" @open="selectDataset" />
      </aside>

      <main class="content" v-loading="datasets.loading" :aria-busy="datasets.loading">
        <div v-if="datasets.error" class="workspace-error">
          <el-alert :title="datasets.error" type="error" :closable="false" show-icon />
          <el-button :icon="Refresh" @click="datasets.refresh">重新載入</el-button>
          <InferencePanel v-if="datasets.selected" :key="datasets.selected" :id="datasets.selected" />
        </div>
        <DatasetWorkspace v-if="datasets.workspace" :key="datasets.workspace.dataset.id"
          v-bind="datasets.workspace" />
        <div v-else class="empty-workspace">
          <el-empty v-if="!datasets.loading && !datasets.error" :image-size="76">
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
