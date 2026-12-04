<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  job: { type: Object, required: true },
  result: { type: Object, required: true },
})
const stage = ref('S1')
const page = ref(1)
const pageSize = 25
const facts = computed(() => props.result.stages[stage.value].facts)
const visibleFacts = computed(() => facts.value.slice((page.value - 1) * pageSize, page.value * pageSize))
const stats = computed(() => props.job.statistics)
const sources = { raw: '原始 RDF', 'standard-rdfs': '標準 RDFS' }
</script>

<template>
  <section aria-label="推論結果">
    <h3>推論結果</h3>
    <ul>
      <li>S0 原始 RDF {{ stats.S0.raw_triples }} 筆，領域事實 {{ stats.S0.domain_facts }} 筆</li>
      <li>S1 領域事實 {{ stats.S1.domain_facts }} 筆（新增 {{ stats.S1.domain_added }} 筆）</li>
      <li>標準 RDFS 閉包 {{ stats.S1.closure_triples }} 筆（推得 {{ stats.S1.inferred_triples }} 筆）</li>
    </ul>
    <el-radio-group v-model="stage" aria-label="比較階段" @change="page = 1">
      <el-radio-button value="S0">S0 原始 RDF</el-radio-button>
      <el-radio-button value="S1">S1 標準 RDFS</el-radio-button>
    </el-radio-group>
    <el-table :data="visibleFacts" aria-label="領域三元組">
      <el-table-column label="主詞" min-width="160">
        <template #default="{ row }">{{ row.triple[0] }}</template>
      </el-table-column>
      <el-table-column label="述詞" min-width="160">
        <template #default="{ row }">{{ row.triple[1] }}</template>
      </el-table-column>
      <el-table-column label="受詞" min-width="160">
        <template #default="{ row }">{{ row.triple[2] }}</template>
      </el-table-column>
      <el-table-column label="來源" width="125">
        <template #default="{ row }">{{ sources[row.source] }}</template>
      </el-table-column>
    </el-table>
    <el-pagination v-model:current-page="page" :page-size="pageSize" :total="facts.length"
      layout="prev, pager, next" :pager-count="5" />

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
        <dt>模式與規則版本</dt><dd>僅標準 RDFS · 未使用自訂規則</dd>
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
dt { font-weight: 600; }
dd { margin-inline-start: 0; margin-block-end: 8px; }
details details { margin-block-start: 8px; }
</style>
