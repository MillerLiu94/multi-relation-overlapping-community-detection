<script setup>
import { Check, Document, Refresh } from '@element-plus/icons-vue'
import './dataset-library.css'

defineProps({
  items: { type: Array, required: true },
  activeId: { type: String, default: null },
  loading: { type: Boolean, default: false },
})
const emit = defineEmits(['refresh', 'open'])
</script>

<template>
  <section class="dataset-list panel" aria-labelledby="library-heading">
    <div class="library-heading">
      <h2 id="library-heading">已保存資料集 <span>{{ items.length }}</span></h2>
      <el-button text :icon="Refresh" aria-label="重新整理資料集"
        :disabled="loading" @click="emit('refresh')" />
    </div>
    <p v-if="!items.length && !loading" class="library-empty">尚無資料集</p>
    <el-scrollbar v-if="items.length" max-height="min(54vh, 520px)">
      <div v-for="item in items" :key="item.id" class="dataset-row" :data-dataset-id="item.id">
        <el-button text class="dataset-item" :class="{ active: activeId === item.id }"
          :aria-current="activeId === item.id ? 'true' : undefined" :disabled="loading"
          @click="emit('open', item.id)">
          <el-icon class="dataset-icon" aria-hidden="true"><Document /></el-icon>
          <span class="dataset-meta">
            <strong>{{ item.config.students }} 學生 · {{ item.config.teachers }} 教師</strong>
            <small>{{ new Date(item.created_at).toLocaleString('zh-TW') }}</small>
          </span>
          <el-icon v-if="activeId === item.id" aria-hidden="true"><Check /></el-icon>
        </el-button>
      </div>
    </el-scrollbar>
  </section>
</template>
