<script setup>
import { computed } from 'vue'
import { validationLabels, inferenceLabels, latticeLabels } from '../flowStatus.js'
import { VIEW_SECTIONS } from '../workbenchSections.js'
import './flow-progress.css'

const props = defineProps({
  hasDataset: { type: Boolean, default: true },
  activeSection: { type: String, default: '' },
  states: {
    type: Object,
    default: () => ({ validation: 'loading', inference: 'loading', lattice: 'loading' }),
  },
})
const emit = defineEmits(['navigate', 'create'])
const viewActive = computed(() => props.hasDataset && VIEW_SECTIONS.includes(props.activeSection))
const isSection = key => props.activeSection === key
</script>

<template>
  <nav class="flow-progress" aria-label="研究流程">
    <ol class="flow-progress-list">
      <li class="flow-step">
        <button v-if="!hasDataset" type="button" class="flow-step-button" aria-current="step"
          @click="emit('create')">
          <span class="flow-step-name">建立資料集</span>
          <span class="flow-step-state">目前</span>
        </button>
        <span v-else class="flow-step-static">
          <span class="flow-step-name">建立資料集</span>
          <span class="flow-step-state">已建立</span>
        </span>
      </li>

      <li class="flow-step">
        <span class="flow-step-arrow" aria-hidden="true">→</span>
        <button v-if="hasDataset" type="button" class="flow-step-button"
          :aria-current="viewActive ? 'step' : undefined" @click="emit('navigate', 'entities')">
          <span class="flow-step-name">檢視資料</span>
          <span v-if="viewActive" class="flow-step-state">目前</span>
        </button>
        <span v-else class="flow-step-static">
          <span class="flow-step-name">檢視資料</span>
          <span class="flow-step-state">未解鎖</span>
        </span>
      </li>

      <li class="flow-step">
        <span class="flow-step-arrow" aria-hidden="true">→</span>
        <button v-if="hasDataset" type="button" class="flow-step-button"
          :aria-current="isSection('validation') ? 'step' : undefined"
          @click="emit('navigate', 'validation')">
          <span class="flow-step-name">資料檢查</span>
          <span class="flow-step-state">{{ validationLabels[states.validation] }}</span>
        </button>
        <span v-else class="flow-step-static">
          <span class="flow-step-name">資料檢查</span>
          <span class="flow-step-state">未解鎖</span>
        </span>
      </li>

      <li class="flow-step flow-step-analysis">
        <span class="flow-step-arrow" aria-hidden="true">→</span>
        <template v-if="hasDataset">
          <div class="flow-analysis-head">
            <span class="flow-step-name">分析</span>
            <span class="flow-step-note">兩者各自獨立，可只做一項</span>
          </div>
          <div class="flow-analysis-actions">
            <button type="button" class="flow-step-button"
              :aria-current="isSection('inference') ? 'step' : undefined"
              @click="emit('navigate', 'inference')">
              <span class="flow-step-name">推論</span>
              <span class="flow-step-state">{{ inferenceLabels[states.inference] }}</span>
            </button>
            <button type="button" class="flow-step-button"
              :aria-current="isSection('lattice') ? 'step' : undefined"
              @click="emit('navigate', 'lattice')">
              <span class="flow-step-name">初始概念格</span>
              <span class="flow-step-state">{{ latticeLabels[states.lattice] }}</span>
            </button>
          </div>
        </template>
        <span v-else class="flow-step-static">
          <span class="flow-step-name">分析</span>
          <span class="flow-step-state">推論／初始概念格 · 未解鎖</span>
        </span>
      </li>
    </ol>
  </nav>
</template>
