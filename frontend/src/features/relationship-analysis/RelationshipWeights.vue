<script setup>
import { nextTick, ref, watch } from 'vue'
import { saveRelationshipWeights } from './api'
import { errorMessage } from '../../shared/http/client'

const props = defineProps({
  profiles: { type: Array, required: true },
  profile: { type: Object, required: true },
  types: { type: Object, required: true },
  disabled: Boolean,
})
const emit = defineEmits(['select', 'saved'])
const draft = ref({})
const editing = ref(false)
const saving = ref(false)
const error = ref('')
const editor = ref(null)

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
  <div class="weight-section">
    <div class="weight-controls">
      <div class="weight-version">
        <span>權重版本</span>
        <el-select :model-value="profile.id" aria-label="權重版本" :disabled="disabled || saving || editing"
          @change="emit('select', $event)">
          <el-option v-for="item in profiles" :key="item.id" :value="item.id" :label="versionLabel(item)" />
        </el-select>
      </div>
      <el-button v-if="!editing" :disabled="disabled" @click="openEditor">另存權重版本</el-button>
    </div>
    <ul v-if="!editing" class="weights-grid">
      <li v-for="(type, id) in types" :key="id">
        <span>{{ id }} {{ type.label }}</span>
        <strong>{{ profile.weights[id] }}</strong>
      </li>
    </ul>
    <form v-else ref="editor" @submit.prevent="save">
      <div class="weights-grid">
        <label v-for="(type, id) in types" :key="id">{{ id }} {{ type.label }}權重
          <el-input-number v-model="draft[id]" :controls="false" :disabled="saving || disabled"
            :aria-label="`${id} ${type.label}權重`"
            :aria-invalid="Boolean(error) && (!Number.isFinite(draft[id]) || draft[id] <= 0)" />
        </label>
      </div>
      <p v-if="error" class="weight-error" role="alert">{{ error }}</p>
      <div class="weight-actions">
        <el-button :disabled="saving || disabled" @click="editing = false">取消</el-button>
        <el-button type="primary" native-type="submit" :loading="saving" :disabled="disabled">保存權重</el-button>
      </div>
    </form>
    <p v-if="profile.example" class="weight-note">示範值為實驗假設，數值與依據待教授確認。</p>
  </div>
</template>

<style scoped>
.weight-section { display: grid; gap: .55rem; font-size: var(--text-sm); }
.weight-controls { display: flex; align-items: end; gap: .65rem; flex-wrap: wrap; }
.weight-version { display: grid; gap: .3rem; width: min(100%, 18rem); }
.weights-grid .el-input-number { width: 100%; }
.weights-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 7.5rem), 1fr)); gap: .45rem; list-style: none; margin: 0; padding: 0; }
.weights-grid li, .weights-grid label { display: grid; gap: .3rem; padding: .5rem .6rem; background: var(--surface-soft); border-radius: 6px; }
.weights-grid strong { font-size: 1.12rem; font-variant-numeric: tabular-nums; overflow-wrap: anywhere; }
.weight-actions { display: flex; margin-top: .65rem; }
.weight-error, .weight-note { margin: 0; font-size: var(--text-sm); }
.weight-error { color: var(--danger); margin-top: .4rem; }
.weight-note { color: var(--muted); }
</style>
