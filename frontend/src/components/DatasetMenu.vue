<script setup>
import { computed, ref, watch } from 'vue'
import { ArrowDown, Check, Files, Plus, Refresh, Search } from '@element-plus/icons-vue'

const props = defineProps({
  items: { type: Array, required: true },
  activeId: { type: String, default: null },
  loading: { type: Boolean, default: false },
})
const emit = defineEmits(['open', 'refresh', 'manage', 'create'])
const open = ref(false)
const search = ref('')
watch(open, value => { if (value) search.value = '' })
const active = computed(() => props.items.find(item => item.id === props.activeId))
const configOf = item => item.config || {}
const peopleCount = item => {
  const config = configOf(item)
  const students = Number(config.students) || 0
  const teachers = Number(config.teachers) || 0
  const overlap = Number(config.overlapping_people) || 0
  return Math.max(0, students + teachers - overlap)
}
const summary = item => {
  const config = configOf(item)
  return `${peopleCount(item)} 人 · ${Number(config.students) || 0} 學生 · ${Number(config.teachers) || 0} 教師`
}
const overlapNote = item => {
  const overlap = Number(configOf(item).overlapping_people) || 0
  return overlap ? `${overlap} 人重疊 · ` : ''
}
const date = item => {
  const value = new Date(item.created_at)
  const pad = number => String(number).padStart(2, '0')
  return `${value.getFullYear()}/${value.getMonth() + 1}/${value.getDate()} ${pad(value.getHours())}:${pad(value.getMinutes())}`
}
const seed = item => item.config.seed ?? '—'
const searchable = item => `${item.id} ${summary(item)} seed ${seed(item)} ${date(item)}`.toLowerCase()
const filtered = computed(() => {
  const query = search.value.trim().toLowerCase()
  return query ? props.items.filter(item => searchable(item).includes(query)) : props.items
})
const triggerLabel = computed(() => {
  if (!active.value) return '選擇資料集'
  const courses = Number(configOf(active.value).courses)
  return `${active.value.id.slice(0, 4)} · ${peopleCount(active.value)} 人${Number.isFinite(courses) ? ` · ${courses} 課程` : ''}`
})

function choose(item) {
  emit('open', item.id)
  open.value = false
}
function act(name) {
  emit(name)
  open.value = false
}
</script>

<template>
  <el-popover v-model:visible="open" trigger="click" placement="bottom-end"
    popper-class="dataset-popover" :width="360">
    <template #reference>
      <el-button class="dataset-trigger-button" :loading="loading" aria-label="資料集庫" :aria-expanded="open">
        <span class="dataset-trigger-text">{{ triggerLabel }}</span>
        <el-icon class="el-icon--right"><ArrowDown /></el-icon>
      </el-button>
    </template>

    <div class="dataset-panel">
      <el-input v-model="search" class="dataset-search" size="small" clearable
        :prefix-icon="Search" placeholder="搜尋 ID、日期、seed" aria-label="搜尋資料集" />
      <div class="dataset-list" role="listbox" aria-label="已保存資料集">
        <button v-for="item in filtered" :key="item.id" type="button" role="option"
          class="dataset-option" :class="{ active: item.id === activeId }"
          :data-dataset-id="item.id" :aria-selected="item.id === activeId" @click="choose(item)">
          <span class="dataset-option-meta">
            <strong>{{ summary(item) }}</strong>
            <small>{{ overlapNote(item) }}{{ item.id.slice(0, 8) }} · seed {{ seed(item) }} · {{ date(item) }}</small>
          </span>
          <el-icon v-if="item.id === activeId" class="dataset-check"><Check /></el-icon>
        </button>
        <p v-if="!filtered.length" class="dataset-empty">沒有符合的資料集</p>
      </div>
      <div class="dataset-actions">
        <button type="button" @click="act('refresh')"><el-icon><Refresh /></el-icon>重新整理</button>
        <button type="button" @click="act('manage')"><el-icon><Files /></el-icon>管理資料集</button>
        <button type="button" class="create" data-testid="create-dataset" @click="act('create')"><el-icon><Plus /></el-icon>建立資料集</button>
      </div>
    </div>
  </el-popover>
</template>

<style scoped>
.dataset-trigger-button { font-weight: 500; }
.dataset-trigger-text { display: inline-block; max-width: 220px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
</style>
