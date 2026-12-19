<script setup>
import { computed, ref } from 'vue'
import InferenceEvidence from './InferenceEvidence.vue'
import InferenceComparison from './InferenceComparison.vue'
import InferenceFactsTable from './InferenceFactsTable.vue'
import InferenceWorkLog from './InferenceWorkLog.vue'
import { formatInferenceTime, inferenceModeLabels as modeLabels, stageLabels } from '../inferenceLabels'

const props = defineProps({
  job: { type: Object, required: true },
  result: { type: Object, required: true },
  entities: { type: Array, default: () => [] },
})
const stage = ref('S1')
const view = ref('domain')
const stats = computed(() => props.job.statistics)
const isCustom = computed(() => props.job.mode === 'rdfs-with-custom-rules')
const rows = computed(() => props.result.stages[stage.value][view.value === 'closure' ? 'triples' : 'facts'])
const vocabulary = computed(() => props.job.schema?.vocabulary || {})
const number = value => Number(value).toLocaleString('zh-TW')
const summary = computed(() => {
  const { S0, S1, S2 } = stats.value
  const parts = [
    `S1 在 ${number(S0.raw_triples)} 條原始事實上新增 ${number(S1.domain_added)} 條領域事實、` +
    `${number(S1.inferred_triples)} 條推論三元組；閉包共 ${number(S1.closure_triples)} 條。`,
  ]
  if (isCustom.value && S2) {
    parts.push(`S2 再新增 ${number(S2.domain_added)} 條領域事實（自訂規則 ${number(S2.custom_rule_triples)}、` +
      `規則後 RDFS ${number(S2.post_rules_inferred_triples)}）；閉包共 ${number(S2.closure_triples)} 條。`)
  }
  return parts.join(' ')
})
const jobLine = computed(() => [
  `#${props.job.id.slice(0, 8)}`, modeLabels[props.job.mode],
  formatInferenceTime(props.job.created_at),
].filter(Boolean).join(' · '))
</script>

<template>
  <section aria-label="推論結果" class="inference-result stack gap-4">
    <section class="inference-block">
      <h3 class="block-title">推論結果</h3>
      <p class="result-job">{{ jobLine }}</p>
      <el-alert v-if="result.replay_comparison" class="replay-alert"
        :type="result.replay_comparison.equivalent ? 'success' : 'warning'"
        :title="result.replay_comparison.equivalent ? '重跑結果與原工作 RDF 圖等價' : '重跑結果與原工作 RDF 圖不等價'"
        :closable="false">
        <span>原工作 <code>{{ result.replay_comparison.source_job_id }}</code>；</span>
        <span v-for="(equivalent, name) in result.replay_comparison.stages" :key="name">
          {{ name }} {{ equivalent ? '等價' : '不等價' }}；
        </span>
      </el-alert>
      <p class="result-summary">{{ summary }}</p>
      <details class="result-stats">
        <summary>完整統計</summary>
        <ul>
          <li>S0 原始 RDF {{ stats.S0.raw_triples }} 筆，領域事實 {{ stats.S0.domain_facts }} 筆</li>
          <li>S1 領域事實共 {{ stats.S1.domain_facts }} 筆</li>
          <li>完整閉包共 {{ stats.S1.closure_triples }} 筆；標準 RDFS 新增三元組 {{ stats.S1.inferred_triples }} 筆</li>
          <li>標準 RDFS 新增領域事實 {{ stats.S1.domain_added }} 筆（使用此工作的白名單）</li>
          <template v-if="isCustom">
            <li>S2 領域事實共 {{ stats.S2.domain_facts }} 筆；相較 S1 新增 {{ stats.S2.domain_added }} 筆</li>
            <li>自訂規則新增 {{ stats.S2.custom_rule_triples }} 個三元組；規則後 RDFS 新增 {{ stats.S2.post_rules_inferred_triples }} 個</li>
            <li>共同參與配對：R1 {{ stats.S2.relationship_counts.R1 }} 組、R2 {{ stats.S2.relationship_counts.R2 }} 組</li>
          </template>
        </ul>
      </details>
    </section>

    <section class="inference-block">
      <h3 class="block-title">事實檢視</h3>
      <div class="control-group">
        <span class="control-label">檢視階段</span>
        <el-radio-group v-model="stage" aria-label="檢視階段">
          <el-radio-button value="S0">{{ stageLabels.S0 }}</el-radio-button>
          <el-radio-button value="S1">{{ stageLabels.S1 }}</el-radio-button>
          <el-radio-button v-if="isCustom" value="S2">{{ stageLabels.S2 }}</el-radio-button>
        </el-radio-group>
      </div>
      <p class="control-hint">S0 原始資料 → S1 標準 RDFS → S2 自訂規則後 RDFS。領域事實只含白名單詞彙；完整閉包含 Schema 與型別三元組。</p>
      <InferenceFactsTable v-model:view="view" :rows="rows" :stage="stage"
        :entities="entities" :vocabulary="vocabulary" />
    </section>

    <section class="inference-block">
      <h3 class="block-title">證據、比較與驗證</h3>
      <InferenceEvidence v-if="isCustom" :relationships="result.rule_relationships" />
      <InferenceComparison v-if="result.comparison" :comparison="result.comparison" />

      <details class="validation-details">
        <summary>原始 RDF 驗證：{{ result.validation.issues.length ? result.validation.issues.length + ' 項' : '無發現' }}</summary>
        <p v-if="!result.validation.issues.length">無驗證發現</p>
        <ul v-else>
          <li v-for="(issue, index) in result.validation.issues" :key="index">
            {{ issue.message }}
            <code>{{ issue.source || issue.entity }} {{ issue.predicate }} {{ issue.target }}
              {{ issue.required_role || issue.value }}</code>
          </li>
        </ul>
      </details>
    </section>

    <InferenceWorkLog :job="job" :result="result" :is-custom="isCustom" />
  </section>
</template>

<style scoped>
.result-job { margin: 0; color: var(--muted); font-size: var(--text-sm); }
.replay-alert { margin: 0; }
.replay-alert.el-alert--success.is-light { color: #1f6b4a; background-color: #e5f3ec; }
.replay-alert.el-alert--warning.is-light { color: #7a5200; background-color: #fdf1d9; }
.replay-alert :deep(.el-alert__title),
.replay-alert :deep(.el-alert__description),
.replay-alert :deep(.el-alert__description code) { color: inherit; }
.result-summary { margin: 0; }
.result-stats { margin: 0; color: var(--muted); font-size: var(--text-sm); }
.result-stats summary { cursor: pointer; width: fit-content; font-weight: 600; }
.result-stats[open] summary { margin-bottom: var(--space-2); }
.result-stats ul { display: grid; gap: var(--space-1); margin: 0; padding-left: 1.15rem; }
.control-group { display: flex; align-items: center; gap: var(--space-2); flex-wrap: wrap; }
.control-label { color: var(--muted); font-size: var(--text-sm); font-weight: 600; }
.control-hint { margin: 0; color: var(--muted); font-size: var(--text-sm); }
.validation-details { margin: 0; }
.validation-details summary { cursor: pointer; width: fit-content; font-weight: 600; }
.validation-details p { margin: 0; font-size: var(--text-sm); }
.validation-details ul { display: grid; gap: var(--space-1); margin: 0; padding-left: 1.15rem; font-size: var(--text-sm); }
</style>
