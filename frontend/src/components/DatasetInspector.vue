<script setup>
import { computed } from 'vue'
import { Close } from '@element-plus/icons-vue'

const props = defineProps({
  dataset: { type: Object, required: true },
  selection: { type: Object, default: null },
  counts: { type: Object, required: true },
  relationCount: { type: Number, default: 0 },
})
defineEmits(['close'])

const typeNames = { person: '人物', course: '課程', community: '社團' }
const properties = computed(() => Object.entries(props.selection?.properties || {})
  .map(([label, values]) => [label, [].concat(values).join('、')]))
const entityCount = computed(() => props.counts.person + props.counts.course + props.counts.community)
</script>

<template>
  <aside class="dataset-inspector" aria-label="檢視器">
    <div class="inspector-bar">
      <span class="eyebrow">Inspector</span>
      <button type="button" class="inspector-close" aria-label="收合檢視器" @click="$emit('close')">
        <el-icon><Close /></el-icon>
      </button>
    </div>

    <template v-if="selection">
      <section class="selection-head property-card">
        <span class="selection-type" :class="selection.type">{{ typeNames[selection.type] || '實體' }}</span>
        <h3>{{ selection.label }}</h3>
        <code v-if="selection.id">{{ selection.id }}</code>
      </section>
      <el-descriptions v-if="properties.length" :column="1" border class="selection-properties">
        <el-descriptions-item v-for="[label, value] in properties" :key="label" :label="label">
          {{ value }}
        </el-descriptions-item>
      </el-descriptions>
      <p v-else class="inspector-note">此實體沒有可顯示的屬性。</p>
    </template>

    <template v-else>
      <div class="selection-head">
        <span class="selection-type">資料集</span>
        <h3>資料集摘要</h3>
      </div>
      <div class="summary-grid">
        <div><b>{{ counts.person }}</b><span>人物</span></div>
        <div><b>{{ counts.course }}</b><span>課程</span></div>
        <div><b>{{ counts.community }}</b><span>社團</span></div>
        <div><b>{{ relationCount }}</b><span>關係</span></div>
      </div>
      <p class="inspector-note">
        點選二元表的列或互動圖的節點，這裡會顯示該實體的屬性與識別碼。
      </p>
      <dl class="property-list meta-list kv-list">
        <div><dt>實體總數</dt><dd>{{ entityCount }}</dd></div>
        <div><dt>生成器</dt><dd>{{ dataset.generator_version || '未記錄' }}</dd></div>
        <div><dt>隨機種子</dt><dd>{{ dataset.config?.seed ?? '—' }}</dd></div>
        <div v-if="dataset.person_relationship_rule_version"><dt>關係規則</dt><dd>{{ dataset.person_relationship_rule_version }}</dd></div>
      </dl>
    </template>
  </aside>
</template>
