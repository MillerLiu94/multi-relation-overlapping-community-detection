<script setup>
import { computed, ref } from 'vue'
import { ElMessageBox } from 'element-plus'
import { Check, Delete, Document, Refresh } from '@element-plus/icons-vue'
import './dataset-library.css'

const props = defineProps({
  items: { type: Array, required: true },
  activeId: { type: String, default: null },
  selectedIds: { type: Array, required: true },
  loading: { type: Boolean, default: false },
  deleting: { type: Boolean, default: false },
  compact: { type: Boolean, default: false },
  manageOnOpen: { type: Boolean, default: false },
})
const emit = defineEmits(['update:selectedIds', 'refresh', 'open', 'remove-selected'])
const managing = ref(props.manageOnOpen)
const busy = computed(() => props.loading || props.deleting)
const allSelected = computed(() => props.items.length > 0 && props.items.every(item => props.selectedIds.includes(item.id)))
const dateLabel = value => {
  const date = new Date(value)
  const pad = number => String(number).padStart(2, '0')
  return `${date.getFullYear()}/${date.getMonth() + 1}/${date.getDate()} ${pad(date.getHours())}:${pad(date.getMinutes())}`
}

function toggleManagement() {
  managing.value = !managing.value
  if (!managing.value) emit('update:selectedIds', [])
}

function selectAll(checked) {
  emit('update:selectedIds', checked ? props.items.map(item => item.id) : [])
}

function selectItem(id, checked) {
  const next = new Set(props.selectedIds)
  checked ? next.add(id) : next.delete(id)
  emit('update:selectedIds', [...next])
}

async function confirmDelete() {
  const ids = [...props.selectedIds]
  try {
    await ElMessageBox.confirm(`確定刪除選取的 ${ids.length} 個資料集？此操作無法復原。`, '刪除資料集', {
      confirmButtonText: '刪除', cancelButtonText: '取消', type: 'warning',
    })
    emit('remove-selected', ids)
  } catch { /* The user cancelled the confirmation. */ }
}
</script>

<template>
  <section class="dataset-list" :class="{ panel: !compact, 'compact-list': compact }"
    :aria-labelledby="compact ? undefined : 'library-heading'" :aria-label="compact ? '資料集庫' : undefined">
    <div v-if="!compact" class="library-heading">
      <h2 id="library-heading">已保存資料集 <span>{{ items.length }}</span></h2>
      <el-button text :icon="Refresh" aria-label="重新整理資料集"
        :disabled="busy" @click="emit('refresh')" />
    </div>
    <div v-if="items.length" class="library-tools">
      <el-button link :icon="managing ? Check : Delete" :aria-expanded="managing"
        aria-controls="dataset-selection" :disabled="busy" @click="toggleManagement">
        {{ managing ? '完成管理' : '管理資料集' }}
      </el-button>
    </div>
    <div v-show="managing && items.length" id="dataset-selection" class="dataset-selection">
      <el-checkbox :model-value="allSelected" :indeterminate="!allSelected && !!selectedIds.length"
        :disabled="busy" @change="selectAll">全選</el-checkbox>
      <el-button type="danger" plain size="small" :loading="deleting"
        :disabled="busy || !selectedIds.length" @click="confirmDelete">刪除選取（{{ selectedIds.length }}）</el-button>
    </div>
    <p v-if="!items.length && !loading" class="library-empty">尚無資料集</p>
    <el-scrollbar v-if="items.length" max-height="min(54vh, 520px)">
      <div v-for="item in items" :key="item.id" class="dataset-row" :data-dataset-id="item.id">
        <el-checkbox v-if="managing" :model-value="selectedIds.includes(item.id)" :disabled="busy"
          :aria-label="`選取資料集 ${item.id.slice(0, 8)}`" @change="selectItem(item.id, $event)" />
        <el-button text class="dataset-item" :class="{ active: activeId === item.id }"
          :aria-current="activeId === item.id ? 'true' : undefined" :disabled="busy"
          @click="emit('open', item.id)">
          <el-icon class="dataset-icon" aria-hidden="true"><Document /></el-icon>
          <span class="dataset-meta">
            <strong>{{ item.config.students }} 學生 · {{ item.config.teachers }} 教師</strong>
            <small>{{ dateLabel(item.created_at) }} · seed {{ item.config.seed ?? '—' }}</small>
          </span>
          <el-icon v-if="activeId === item.id" aria-hidden="true"><Check /></el-icon>
        </el-button>
      </div>
    </el-scrollbar>
  </section>
</template>
