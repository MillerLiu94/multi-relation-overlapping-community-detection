<script setup>
import { computed, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { Setting } from '@element-plus/icons-vue'
import { createDataset, errorMessage } from '../api'

const emit = defineEmits(['created'])
const busy = ref(false)
const basicFields = [['students', '學生人數'], ['teachers', '教師人數'], ['courses', '課程數'], ['communities', '社團數']]
const form = reactive({
  students: 10, teachers: 3, overlapping_people: 1, courses: 5, communities: 3, seed: 42,
  friends: { minimum: 0, maximum: 3 },
  blood: { minimum: 0, maximum: 2 },
  attributes: {
    person_interests: { minimum: 1, maximum: 3 }, person_expertise: { minimum: 1, maximum: 2 },
    course_fields: { minimum: 1, maximum: 2 }, course_methods: { minimum: 1, maximum: 2 },
    community_themes: { minimum: 1, maximum: 2 }, community_activities: { minimum: 1, maximum: 2 },
  },
  relations: Object.fromEntries(['enrollment', 'teaching', 'membership'].map(key => [key, {
    source: { minimum: 0, maximum: 10 }, target: { minimum: 0, maximum: 10 },
  }])),
})
const attributes = [
  ['person_interests', '人物興趣', 6], ['person_expertise', '人物專長', 5],
  ['course_fields', '課程領域', 6], ['course_methods', '課程教學型態', 3],
  ['community_themes', '社團主題', 6], ['community_activities', '社團活動特徵', 4],
]
const relations = [['enrollment', '人物選修課程'], ['teaching', '人物教授課程'], ['membership', '人物參與社團']]
const attributeError = computed(() => {
  for (const [key, label, capacity] of attributes) {
    const { minimum, maximum } = form.attributes[key]
    if (!Number.isInteger(minimum) || !Number.isInteger(maximum) ||
        minimum < 0 || minimum > maximum || maximum > capacity) {
      return `${label}：請輸入 0–${capacity} 的整數，且最小值不得大於最大值。`
    }
  }
  return ''
})
const rangeError = (range, label) => {
  const { minimum, maximum } = range
  return !Number.isInteger(minimum) || !Number.isInteger(maximum) || minimum < 0 || minimum > maximum
    ? `${label}數：請輸入非負整數，且最小值不得大於最大值。` : ''
}
const friendError = computed(() => rangeError(form.friends, '好友'))
const bloodError = computed(() => rangeError(form.blood, '血緣'))
const errors = computed(() => [attributeError.value, friendError.value, bloodError.value].filter(Boolean))

async function submit() {
  if (errors.value.length || busy.value) return
  busy.value = true
  try { emit('created', await createDataset(form)); ElMessage.success('資料集已建立並保存。') }
  catch (error) { ElMessage.error(errorMessage(error)) }
  finally { busy.value = false }
}
</script>

<template>
  <el-form class="form-panel" label-position="top" @submit.prevent="submit">
    <h2>資料集規模</h2>
    <div class="number-grid">
      <el-form-item v-for="[key, label] in basicFields" :key="key" :label="label">
        <el-input-number controls-position="right" v-model="form[key]" :min="0" />
      </el-form-item>
    </div>
    <el-collapse class="advanced-settings">
      <el-collapse-item name="advanced">
        <template #title>
          <el-icon aria-hidden="true"><Setting /></el-icon>
          <span>進階設定</span>
        </template>
        <h3>身分與重現設定</h3>
        <div class="number-grid">
          <el-form-item label="兼具身分"><el-input-number controls-position="right" v-model="form.overlapping_people" :min="0" /></el-form-item>
          <el-form-item label="隨機種子"><el-input-number controls-position="right" v-model="form.seed" :min="0" /></el-form-item>
        </div>
        <h3>每個物件的屬性數量範圍</h3>
        <div v-for="[key, label, capacity] in attributes" :key="key" class="range-row">
          <span>{{ label }}</span>
          <el-input-number controls-position="right" v-model="form.attributes[key].minimum" :min="0" :max="capacity" :precision="0" :aria-label="label + '最小值'" />
          <span class="to">至</span>
          <el-input-number controls-position="right" v-model="form.attributes[key].maximum" :min="0" :max="capacity" :precision="0" :aria-label="label + '最大值'" />
        </div>
        <h3>每個人物的關係數量範圍</h3>
        <div v-for="[key, label] in [['friends', '好友數'], ['blood', '血緣數']]" :key="key" class="range-row">
          <span>{{ label }}</span>
          <el-input-number controls-position="right" v-model="form[key].minimum" :min="0" :precision="0" :aria-label="label + '最小值'" />
          <span class="to">至</span>
          <el-input-number controls-position="right" v-model="form[key].maximum" :min="0" :precision="0" :aria-label="label + '最大值'" />
        </div>
        <h3>關係數量上下限 <small>分別限制每個來源與目標物件</small></h3>
        <div v-for="[key, label] in relations" :key="key" class="relation-row">
          <strong>{{ label }}</strong>
          <div v-for="[direction, side] in [['source', '來源'], ['target', '目標']]" :key="direction" class="range-row">
            <span>{{ side }}</span>
            <el-input-number controls-position="right" v-model="form.relations[key][direction].minimum" :min="0" :max="10" :aria-label="`${label}${side}最小值`" />
            <span class="to">至</span>
            <el-input-number controls-position="right" v-model="form.relations[key][direction].maximum" :min="0" :max="10" :aria-label="`${label}${side}最大值`" />
          </div>
        </div>
      </el-collapse-item>
    </el-collapse>
    <el-alert v-for="error in errors" :key="error" :title="error" type="error" :closable="false" show-icon />
    <p class="field-hint generator-hint">不確定要填什麼時，可直接使用預設值。</p>
    <el-button class="generate-submit" type="primary" native-type="submit" size="large"
      :loading="busy" :disabled="!!errors.length">生成並保存小型資料集</el-button>
  </el-form>
</template>

<style scoped>
.number-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 0 16px; margin-top: 16px; }
.number-grid .el-input-number { width: 100%; }
.advanced-settings { margin: 12px 0 20px; }
.advanced-settings :deep(.el-collapse-item__header) { gap: 8px; min-height: 48px; }
.advanced-settings h3 small { display: block; margin-top: 4px; color: var(--muted); font-weight: 400; }
.range-row {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(70px, 88px) auto minmax(70px, 88px);
  align-items: center;
  gap: 8px;
  padding-block: 8px;
  border-top: 1px solid var(--line);
  font-size: var(--text-sm);
}
.range-row .el-input-number { width: 100%; }
.relation-row { margin-top: 12px; }
.relation-row > strong { display: block; margin-bottom: 4px; }
.to { text-align: center; color: var(--muted); }
.generator-hint { margin: 0 0 8px; }
.generate-submit { width: 100%; margin-top: 4px; }
.form-panel .el-alert { margin-bottom: 12px; }
</style>
