<script setup>
import { computed, ref } from 'vue'
import { ArrowRight, User, Reading, School } from '@element-plus/icons-vue'

const props = defineProps({
  entities: { type: Array, required: true },
  detail: { type: Boolean, default: true },
})
const emit = defineEmits(['select'])
const types = [
  { key: 'person', label: '人物', icon: User },
  { key: 'course', label: '課程', icon: Reading },
  { key: 'community', label: '社團', icon: School },
]
const category = ref('person')
const selected = ref(null)
const grouped = computed(() => {
  const groups = { person: [], course: [], community: [] }
  for (const entity of props.entities) groups[entity.type]?.push(entity)
  return groups
})
const items = computed(() => grouped.value[category.value])
function selectEntity(item) {
  selected.value = item
  emit('select', item)
}
</script>

<template>
  <section aria-labelledby="entities-heading">
    <div class="entity-heading">
      <h2 id="entities-heading">資料實體</h2>
      <el-radio-group v-model="category" aria-label="實體類型" @change="selected = null">
        <el-radio-button v-for="type in types" :key="type.key" :value="type.key">
          <el-icon aria-hidden="true"><component :is="type.icon" /></el-icon>
          {{ type.label }} {{ grouped[type.key].length }}
        </el-radio-button>
      </el-radio-group>
    </div>
    <el-empty v-if="!items.length" description="此類型沒有資料" :image-size="60" />
    <div v-else class="entity-browser" :class="{ 'single-column': !detail }">
      <el-scrollbar :key="category" max-height="min(52vh, 480px)">
        <ul class="entity-list">
          <li v-for="item in items" :key="item.id">
            <el-button text class="entity-item" :class="{ active: selected?.id === item.id }"
              :aria-pressed="selected?.id === item.id" @click="selectEntity(item)">
              <span class="entity-label">
                <strong>{{ item.label }}</strong>
                <small>{{ item.id.split('/').at(-1) }}</small>
              </span>
              <el-icon aria-hidden="true"><ArrowRight /></el-icon>
            </el-button>
          </li>
        </ul>
      </el-scrollbar>
      <section v-if="selected && detail" class="property-card" aria-live="polite">
        <h3>{{ selected.label }}</h3>
        <el-descriptions v-if="Object.keys(selected.properties).length" :column="1" border>
          <el-descriptions-item v-for="(values, name) in selected.properties" :key="name" :label="name">
            {{ values.join('、') }}
          </el-descriptions-item>
        </el-descriptions>
        <p v-else>此實體沒有屬性。</p>
      </section>
      <p v-else-if="!selected && detail" class="entity-hint">選取一筆實體以檢視屬性。</p>
    </div>
  </section>
</template>

<style scoped>
.entity-heading { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 18px; }
.entity-heading h2 { margin: 0; }
.entity-heading :deep(.el-radio-button__inner) { display: flex; align-items: center; gap: 4px; padding-inline: clamp(7px, 1.2vw, 14px); }
.entity-browser { display: grid; grid-template-columns: minmax(260px, 360px) minmax(0, 1fr); align-items: start; gap: 28px; }
.entity-browser.single-column { grid-template-columns: minmax(0, 1fr); }
.entity-list { margin: 0; padding: 0; list-style: none; border-top: 1px solid var(--line); }
.entity-list li { border-bottom: 1px solid var(--line); }
.entity-list .entity-item { width: 100%; min-height: 46px; padding: 8px; border-radius: 0; text-align: start; }
.entity-item > :deep(span) { display: flex; width: 100%; align-items: center; justify-content: space-between; gap: 8px; }
.entity-item.active { background: var(--accent-soft); color: var(--accent); }
.entity-label { display: grid; gap: 4px; min-width: 0; white-space: normal; overflow-wrap: anywhere; }
.entity-label strong { font-weight: 600; }
.entity-label small, .entity-hint { color: var(--muted); font-size: var(--text-sm); }
.entity-hint { margin: 0; padding: 16px; border-radius: 8px; background: var(--page); }
.property-card { min-width: 0; overflow-wrap: anywhere; }
.property-card h3 { margin: 0 0 12px; font-size: var(--text-lg); }
@media (max-width: 920px) { .entity-browser { grid-template-columns: minmax(0, 1fr); gap: 16px; } }
</style>
