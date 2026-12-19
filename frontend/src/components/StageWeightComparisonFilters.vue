<script setup>
import { personLabel, stageLabels } from '../inferenceLabels'
import StageChip from './StageChip.vue'

const props = defineProps({
  available: { type: Array, required: true },
  stages: { type: Array, required: true },
  people: { type: Array, required: true },
  pair: { type: Array, required: true },
})
const emit = defineEmits(['update:stages', 'update:pair'])

function toggleStage(stage) {
  const next = props.stages.includes(stage)
    ? props.stages.filter(name => name !== stage)
    : [...props.stages, stage]
  emit('update:stages', props.available.filter(name => next.includes(name)))
}

function setPerson(index, value) {
  const next = [...props.pair]
  next[index] = value || ''
  emit('update:pair', next)
}
</script>

<template>
  <div class="comparison-fields stack gap-3">
    <div class="field" role="group" aria-labelledby="stage-picker-label">
      <div class="field-head">
        <span id="stage-picker-label" class="field-label">比較階段</span>
        <span class="field-hint">至少選兩個階段</span>
      </div>
      <div class="stage-chips cluster">
        <StageChip v-for="stage in available" :key="stage" :stage="stage" :label="stageLabels[stage]"
          :selected="stages.includes(stage)" @select="toggleStage" />
      </div>
    </div>

    <div v-if="people.length >= 2" class="field" role="group" aria-label="人物配對（選填）">
      <div class="field-head">
        <span class="field-label">人物配對（選填）</span>
        <span class="field-hint">選兩位人物可對照其權重與證據</span>
      </div>
      <div class="filters">
        <div v-for="(label, index) in ['第一位人物', '第二位人物']" :key="label" class="field">
          <span class="field-label" aria-hidden="true">{{ label }}</span>
          <el-select :model-value="pair[index]" :aria-label="label" clearable filterable
            placeholder="選擇人物" @update:model-value="setPerson(index, $event)">
            <el-option v-for="person in people" :key="person.id" :value="person.id"
              :disabled="person.id === pair[1 - index]"
              :label="`${personLabel(person)} · ${person.id}`" />
          </el-select>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.field-head .field-label { font-weight: 600; letter-spacing: .02em; }
</style>
