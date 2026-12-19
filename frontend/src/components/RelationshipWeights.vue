<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { errorMessage, saveRelationshipWeights } from '../api'

const props = defineProps({
  profiles: { type: Array, required: true },
  profile: { type: Object, required: true },
  types: { type: Object, required: true },
  coverage: { type: Object, default: () => ({}) },
  absence: { type: Object, default: () => ({}) },
  disabled: Boolean,
})
const emit = defineEmits(['select', 'saved'])
const draft = ref({})
const editing = ref(false)
const saving = ref(false)
const error = ref('')
const editor = ref(null)
const statusText = { complete: '涵蓋完整', not_generated: '尚未生成', unknown: '涵蓋狀態未知' }
const absenceText = value => value === 0 ? '未列配對判為 0' : '未列配對保留未知'
const typeIds = computed(() => Object.keys(props.types))
const uniformCoverage = computed(() => {
  const ids = typeIds.value
  if (!ids.length) return false
  const [first] = ids
  return ids.every(id => props.coverage[id] === props.coverage[first] && props.absence[id] === props.absence[first])
})

watch(() => props.profile.id, () => {
  draft.value = { ...props.profile.weights }
  error.value = ''
}, { immediate: true })

function versionLabel(profile) {
  return profile.example ? '示範權重（' + Object.values(profile.weights).join('、') + '）' : profile.id.slice(11, 23)
}

async function openEditor() {
  draft.value = { ...props.profile.weights }
  error.value = ''
  editing.value = true
  await nextTick()
  editor.value?.querySelector('input')?.focus()
}

async function save() {
  error.value = ''
  if (Object.values(draft.value).some(weight => !Number.isFinite(weight) || weight <= 0)) {
    error.value = '四種關係的權重都須填入有限正數。'
    return
  }
  saving.value = true
  try {
    emit('saved', await saveRelationshipWeights(draft.value))
    editing.value = false
  } catch (failure) {
    error.value = errorMessage(failure)
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="weight-section stack gap-2">
    <div class="weight-controls cluster gap-3">
      <div class="weight-version field">
        <span class="field-label">權重版本</span>
        <el-select :model-value="profile.id" aria-label="權重版本" :disabled="disabled || saving || editing"
          :teleported="false" @change="emit('select', $event)">
          <el-option v-for="item in profiles" :key="item.id" :value="item.id" :label="versionLabel(item)" />
        </el-select>
      </div>
      <el-button v-if="!editing" text :disabled="disabled" @click="openEditor">另存權重版本</el-button>
    </div>
    <section class="types-panel stack gap-3" aria-label="逐類配對判讀">
      <div class="types-meta">
        <span class="types-caption">關係類型</span>
        <p v-if="profile.example" class="weight-note">示範值為實驗假設，數值與依據待教授確認。</p>
      </div>
      <ul v-if="!editing" class="types-grid" aria-label="目前關係權重">
        <li v-for="(type, id) in types" :key="id">
          <strong class="type-name">{{ id }} {{ type.label }}</strong>
          <p class="type-weight"><span>權重</span><strong>{{ profile.weights[id] }}</strong></p>
          <p v-if="!uniformCoverage" class="type-coverage">
            <span>{{ statusText[coverage[id]] }}</span>
            <span>{{ absenceText(absence[id]) }}</span>
          </p>
        </li>
      </ul>
      <form v-else ref="editor" class="stack gap-2" @submit.prevent="save">
        <div class="types-grid types-edit">
          <label v-for="(type, id) in types" :key="id" class="field">
            <span class="type-name field-label">{{ id }} {{ type.label }}</span>
            <el-input-number v-model="draft[id]" :controls="false" :disabled="saving || disabled"
              :aria-label="`${id} ${type.label}權重`"
              :aria-invalid="Boolean(error) && (!Number.isFinite(draft[id]) || draft[id] <= 0)" />
            <span v-if="!uniformCoverage" class="type-coverage">
              <span>{{ statusText[coverage[id]] }}</span>
              <span>{{ absenceText(absence[id]) }}</span>
            </span>
          </label>
        </div>
        <p v-if="error" class="weight-error" role="alert">{{ error }}</p>
        <div class="weight-actions cluster gap-2">
          <el-button text :disabled="saving || disabled" @click="editing = false">取消</el-button>
          <el-button type="primary" native-type="submit" :loading="saving" :disabled="disabled">保存權重</el-button>
        </div>
      </form>
      <p v-if="uniformCoverage" class="types-uniform">
        <span class="coverage-caption">配對判讀</span>
        <span>四類皆{{ statusText[coverage[typeIds[0]]] }} · {{ absenceText(absence[typeIds[0]]) }}</span>
      </p>
    </section>
  </div>
</template>

<style scoped>
.weight-section { font-size: var(--text-sm); }
.weight-controls { align-items: end; }
.weight-version { width: min(100%, 18rem); }
.weight-version .field-label { font-weight: 600; }
.types-panel { width: fit-content; max-width: 100%; padding: .7rem .95rem .75rem; background: var(--surface-soft); border-radius: 10px; }
.types-meta { display: flex; flex-wrap: wrap; align-items: baseline; gap: .15rem .75rem; }
.types-caption { color: var(--ink); font-size: var(--text-sm); font-weight: 600; }
.weight-note { margin: 0; color: var(--muted); font-size: var(--text-xs); }
.types-grid { display: grid; grid-template-columns: repeat(4, 9rem); column-gap: 1.25rem; row-gap: .55rem; margin: 0; padding: 0; list-style: none; }
.types-grid > li { display: grid; gap: .2rem; align-content: start; min-width: 0; }
.type-name { color: var(--ink); font-size: var(--text-sm); font-weight: 600; overflow-wrap: anywhere; }
.type-weight { display: flex; align-items: baseline; gap: .35rem; margin: 0; }
.type-weight span { color: var(--muted); font-size: var(--text-xs); }
.type-weight strong { color: var(--accent); font-size: var(--text-base); font-weight: 650; font-variant-numeric: tabular-nums; }
.type-coverage { display: grid; gap: .05rem; margin: 0; color: var(--muted); font-size: var(--text-xs); line-height: 1.45; }
.types-uniform { display: flex; flex-wrap: wrap; align-items: baseline; gap: .15rem .6rem; margin: 0; color: var(--muted); font-size: var(--text-xs); }
.coverage-caption { color: var(--ink); font-size: var(--text-xs); font-weight: 600; }
.weight-actions .el-button + .el-button { margin-left: 0; }
.weight-error { margin: 0; color: var(--danger); font-size: var(--text-sm); }
@media (max-width: 760px) {
  .types-panel { width: 100%; }
  .types-grid { grid-template-columns: repeat(4, minmax(0, 1fr)); column-gap: 1rem; }
}
@media (max-width: 620px) {
  .weight-version { width: 100%; }
  .types-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .55rem 1rem; }
}
</style>
