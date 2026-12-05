<script setup>
import { computed, ref, watch } from 'vue'
import InferenceEvidence from './InferenceEvidence.vue'
import InferenceComparison from './InferenceComparison.vue'

const props = defineProps({
  job: { type: Object, required: true },
  result: { type: Object, required: true },
})
const stage = ref('S1')
const view = ref('domain')
const page = ref(1)
const entityFilter = ref('')
const predicateFilter = ref('')
const sourceFilter = ref('')
const pageSize = 25
const rows = computed(() => props.result.stages[stage.value][view.value === 'closure' ? 'triples' : 'facts'])
const matchingRows = computed(() => {
  const entity = entityFilter.value.trim().toLocaleLowerCase()
  const predicate = predicateFilter.value.trim().toLocaleLowerCase()
  return rows.value.filter(row => {
    const [subject, property, object] = row.triple.map(term => term.toLocaleLowerCase())
    return (!entity || subject.includes(entity) || object.includes(entity)) &&
      (!predicate || property.includes(predicate)) &&
      (!sourceFilter.value || row.source === sourceFilter.value)
  })
})
const visibleFacts = computed(() => matchingRows.value.slice((page.value - 1) * pageSize, page.value * pageSize))
const stats = computed(() => props.job.statistics)
const isCustom = computed(() => props.job.mode === 'rdfs-with-custom-rules')
const sources = { raw: '原始 RDF', schema: '固定 Schema', 'standard-rdfs': '標準 RDFS',
  'custom-rules': '自訂規則', 'post-rules-rdfs': '規則後 RDFS' }
watch([stage, view, entityFilter, predicateFilter, sourceFilter], () => { page.value = 1 })
</script>

<template>
  <section aria-label="推論結果">
    <h3>推論結果</h3>
    <el-alert v-if="result.replay_comparison"
      :type="result.replay_comparison.equivalent ? 'success' : 'warning'"
      :title="result.replay_comparison.equivalent ? '重跑結果與原工作 RDF 圖等價' : '重跑結果與原工作 RDF 圖不等價'"
      :closable="false">
      <span>原工作 <code>{{ result.replay_comparison.source_job_id }}</code>；</span>
      <span v-for="(equivalent, name) in result.replay_comparison.stages" :key="name">
        {{ name }} {{ equivalent ? '等價' : '不等價' }}；
      </span>
    </el-alert>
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
    <el-radio-group v-model="stage" aria-label="比較階段" @change="page = 1">
      <el-radio-button value="S0">S0 原始 RDF</el-radio-button>
      <el-radio-button value="S1">S1 標準 RDFS</el-radio-button>
      <el-radio-button v-if="isCustom" value="S2">S2 規則後 RDFS</el-radio-button>
    </el-radio-group>
    <el-radio-group v-model="view" aria-label="結果範圍" @change="page = 1">
      <el-radio-button value="domain">領域事實</el-radio-button>
      <el-radio-button value="closure">完整閉包</el-radio-button>
    </el-radio-group>
    <div class="filters">
      <el-input v-model="entityFilter" aria-label="實體 URI" placeholder="篩選主詞或受詞 URI" clearable />
      <el-input v-model="predicateFilter" aria-label="RDF 屬性" placeholder="篩選 RDF 屬性 URI" clearable />
      <el-select v-model="sourceFilter" aria-label="來源階段" placeholder="所有來源階段" clearable>
        <el-option v-for="(label, source) in sources" :key="source" :value="source" :label="label" />
      </el-select>
    </div>
    <p v-if="!matchingRows.length">沒有符合的三元組</p>
    <el-table :data="visibleFacts" aria-label="推論三元組">
      <el-table-column label="主詞" min-width="160">
        <template #default="{ row }"><code>{{ row.triple[0] }}</code></template>
      </el-table-column>
      <el-table-column label="述詞" min-width="160">
        <template #default="{ row }"><code>{{ row.triple[1] }}</code></template>
      </el-table-column>
      <el-table-column label="受詞" min-width="160">
        <template #default="{ row }"><code>{{ row.triple[2] }}</code></template>
      </el-table-column>
      <el-table-column label="來源" width="125">
        <template #default="{ row }">{{ sources[row.source] }}</template>
      </el-table-column>
    </el-table>
    <el-pagination v-model:current-page="page" :page-size="pageSize" :total="matchingRows.length"
      layout="prev, pager, next" :pager-count="5" />

    <InferenceEvidence v-if="isCustom" :relationships="result.rule_relationships" />
    <InferenceComparison v-if="result.comparison" :comparison="result.comparison" />

    <h4>原始 RDF 驗證</h4>
    <p v-if="!result.validation.issues.length">無驗證發現</p>
    <ul v-else>
      <li v-for="(issue, index) in result.validation.issues" :key="index">
        {{ issue.message }}
        <code>{{ issue.source || issue.entity }} {{ issue.predicate }} {{ issue.target }}
          {{ issue.required_role || issue.value }}</code>
      </li>
    </ul>

    <details>
      <summary>工作紀錄與確切輸入</summary>
      <dl>
        <dt>工作 ID</dt><dd><code>{{ job.id }}</code></dd>
        <template v-if="job.replay_of"><dt>重跑來源工作 ID</dt><dd><code>{{ job.replay_of }}</code></dd></template>
        <dt>資料集 ID／版本</dt><dd><code>{{ job.dataset_id }} / {{ job.data_version }}</code></dd>
        <dt>資料集基底 IRI</dt><dd><code>{{ job.data_base_iri }}</code></dd>
        <dt>Schema ID／版本</dt><dd><code>{{ job.schema_id }} / {{ job.schema_version }}</code></dd>
        <dt>Schema SHA-256</dt><dd><code>{{ job.schema.sha256 }}</code></dd>
        <dt>外部公理</dt>
        <dd v-for="dependency in job.schema.external_axioms" :key="dependency.axiom">
          <code>{{ dependency.axiom }}</code>
          <a :href="dependency.source">{{ dependency.version }}</a>
        </dd>
        <dt>引擎與設定</dt><dd><code>{{ job.engine }}</code></dd>
        <dt>模式與規則版本</dt><dd>{{ isCustom ? `RDFS 加自訂規則 · ${job.rule_version}` : '僅標準 RDFS · 未使用自訂規則' }}</dd>
        <dt>開始與完成時間</dt><dd>{{ job.started_at }} → {{ job.finished_at }}</dd>
        <dt>結果位置</dt><dd><code>{{ job.result_location }}</code></dd>
      </dl>
      <details>
        <summary>領域詞彙白名單</summary>
        <pre>{{ job.whitelist }}</pre>
      </details>
      <details>
        <summary>原始 RDF</summary>
        <pre>{{ result.raw_turtle }}</pre>
      </details>
      <details>
        <summary>Schema 公理與詞彙對照</summary>
        <pre>{{ result.schema_turtle }}</pre>
        <pre>{{ job.schema.vocabulary }}</pre>
      </details>
    </details>
  </section>
</template>

<style scoped>
pre { white-space: pre-wrap; overflow-wrap: anywhere; }
.filters { display: flex; flex-wrap: wrap; gap: 8px; margin-block: 12px; }
.filters .el-input, .filters .el-select { flex: 1 1 16rem; }
dt { font-weight: 600; }
dd { margin-inline-start: 0; margin-block-end: 8px; }
details details { margin-block-start: 8px; }
</style>
