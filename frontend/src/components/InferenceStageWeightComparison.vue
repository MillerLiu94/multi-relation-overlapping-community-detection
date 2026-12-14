<script setup>
import { computed, ref, watch } from 'vue'
import { errorMessage, readStageWeightComparison } from '../api'
import { personLabel, stageLabels } from '../inferenceLabels'
import StageWeightPair from './StageWeightPair.vue'
import FormalWeightExperimentHistory from './FormalWeightExperimentHistory.vue'

const props = defineProps({ job: { type: Object, required: true }, stages: { type: Array, required: true } })
const available = computed(() => Object.keys(stageLabels).filter(stage =>
  props.stages.includes(stage) && (stage !== 'S2' || props.job.mode === 'rdfs-with-custom-rules')))
const selectedStages = ref([...available.value])
const selectedPair = ref(['', ''])
const result = ref(null)
const people = ref([])
const loading = ref(false)
const error = ref('')
const selectionMessage = ref('')
const peopleById = computed(() => new Map(people.value.map(person => [person.id, person])))
const coverageLabel = { complete: '涵蓋完整', not_generated: '尚未生成', unknown: '涵蓋狀態未知' }

watch(() => [selectedStages.value.join(','), selectedPair.value.join(','), props.job.id],
  async (_, __, onCleanup) => {
    if (selectedStages.value.length < 2) {
      result.value = null
      selectionMessage.value = '請至少選擇兩個階段。'
      error.value = ''
      loading.value = false
      return
    }
    let current = true
    onCleanup(() => { current = false })
    loading.value = true
    error.value = ''
    selectionMessage.value = ''
    result.value = null
    try {
      const selectedPeople = selectedPair.value.every(Boolean) ? selectedPair.value : []
      const saved = await readStageWeightComparison(
        props.job.dataset_id, props.job.id, selectedStages.value, selectedPeople,
      )
      if (current) {
        result.value = saved
        people.value = saved.people
      }
    } catch (failure) {
      if (current) error.value = errorMessage(failure)
    } finally {
      if (current) loading.value = false
    }
  }, { immediate: true },
)
</script>

<template>
  <section class="stage-comparison" aria-label="並排比較推論階段權重" :aria-busy="loading">
    <h3>並排比較推論階段權重</h3>
    <el-select v-model="selectedStages" multiple aria-label="並排比較階段" placeholder="至少選擇兩個階段">
      <el-option v-for="stage in available" :key="stage" :value="stage" :label="stageLabels[stage]" />
    </el-select>
    <div v-if="people.length >= 2" class="pair-filters">
      <el-select v-for="(label, index) in ['第一位人物', '第二位人物']" :key="label"
        v-model="selectedPair[index]" :aria-label="label" clearable filterable placeholder="選擇人物">
        <el-option v-for="person in people" :key="person.id" :value="person.id"
          :disabled="person.id === selectedPair[1 - index]"
          :label="`${personLabel(person)} · ${person.id}`" />
      </el-select>
    </div>
    <p v-if="loading" role="status">正在比較所選階段</p>
    <p v-if="selectionMessage" role="status">{{ selectionMessage }}</p>
    <el-alert v-if="error" :title="error" type="error" :closable="false" />
    <template v-if="result">
      <p class="version">共用資料版本 <code>{{ result.data_version }}</code>；權重版本
        <code>{{ result.weight_profile.id }}</code></p>
      <section aria-label="有效配對變動">
        <h4>全資料集有效配對變動</h4>
        <div v-for="change in result.changes" :key="`${change.from_stage}-${change.to_stage}`" class="change">
          <strong>{{ stageLabels[change.from_stage] }} → {{ stageLabels[change.to_stage] }}</strong>
          <ul>
            <li v-for="(counts, kind) in change.relationships" :key="kind">
              {{ kind }} {{ result.relation_types[kind].label }}：新增 {{ counts.added }}、減少 {{ counts.removed }}
            </li>
          </ul>
        </div>
      </section>
      <div class="stage-results">
        <section v-for="stage in result.stages" :key="stage.stage" class="stage-result"
          :aria-label="`${stageLabels[stage.stage]} 階段摘要`">
          <h4>{{ stageLabels[stage.stage] }}</h4>
          <p>階段事實：{{ stage.fact_state === 'available' ? '已取得' : '無法取得' }}</p>
          <p v-if="!stage.coverage_complete" class="notice">此階段結果涵蓋不完整</p>
          <ul class="coverage">
            <li v-for="(type, kind) in result.relation_types" :key="kind">
              {{ kind }} {{ type.label }}：{{ coverageLabel[stage.coverage[kind]] }}
            </li>
          </ul>
          <details v-if="stage.issues.length">
            <summary>此階段資料問題（{{ stage.issues.length }} 筆）</summary>
            <ul>
              <li v-for="(issue, index) in stage.issues" :key="index">
                <strong>{{ issue.affects.join('、') }}</strong> {{ issue.message }}
                <code>{{ issue.subject }} {{ issue.predicate }} {{ issue.object }}</code>
              </li>
            </ul>
          </details>
          <p v-if="selectedPair.every(Boolean) && !stage.pair">找不到所選人物配對。</p>
          <StageWeightPair v-if="stage.pair" :pair="stage.pair"
            :people="stage.pair.people.map(uri => peopleById.get(uri))" :types="result.relation_types" />
        </section>
      </div>
      <FormalWeightExperimentHistory :job="job" :stages="selectedStages"
        :people="selectedPair.every(Boolean) ? selectedPair : []" :current-result="result" />
    </template>
  </section>
</template>

<style scoped>
.stage-comparison { display: grid; gap: .75rem; margin-block: 1rem; padding: 1rem; border: 0; border-radius: 9px; background: var(--page); }
.stage-comparison h3, .stage-comparison h4, .stage-comparison p { margin: 0; }
.stage-comparison > .el-select { max-width: 40rem; }
.pair-filters { display: flex; flex-wrap: wrap; gap: .6rem; }
.pair-filters .el-select { flex: 1 1 16rem; max-width: 30rem; }
.stage-results { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 24rem), 1fr)); gap: .75rem; }
.stage-result { display: grid; gap: .5rem; min-width: 0; padding: .75rem; border: 0; border-radius: 7px; background: var(--surface); overflow-wrap: anywhere; }
.coverage { display: flex; flex-wrap: wrap; gap: .5rem 1rem; margin: 0; padding: 0; list-style: none; }
.notice, .version { color: var(--muted); font-size: var(--text-sm); }
.change ul { display: flex; flex-wrap: wrap; gap: .35rem 1rem; margin: .35rem 0; padding-left: 1.25rem; }
details { overflow-wrap: anywhere; }
details li code { display: block; }
</style>
