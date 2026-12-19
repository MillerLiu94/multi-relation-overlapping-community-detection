<script setup>
defineProps({
  job: { type: Object, required: true },
  result: { type: Object, required: true },
  isCustom: Boolean,
})
</script>

<template>
  <details class="work-log work-log-block">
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
</template>

<style scoped>
pre { white-space: pre-wrap; overflow-wrap: anywhere; }
.work-log > summary { cursor: pointer; width: fit-content; }
.work-log[open] > summary { margin-bottom: var(--space-3); }
dl { margin: 0; }
dt { font-weight: 600; }
dd { margin-inline-start: 0; margin-block-end: var(--space-2); }
details details { margin-block-start: var(--space-2); }
details details summary { cursor: pointer; width: fit-content; }
</style>
