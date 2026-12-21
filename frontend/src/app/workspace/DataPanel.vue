<script setup>
import { computed, ref } from 'vue'
import { EntityBrowser } from '../../features/datasets/index.js'
import BinaryTable from '../../shared/context-tables/BinaryTable.vue'
import { basicTableKeys, tableCatalog } from '../../shared/context-tables/tableCatalog.js'

const props = defineProps({
  entities: { type: Array, required: true },
  tables: { type: Object, required: true },
  tab: { type: String, default: 'entities' },
})
const emit = defineEmits(['update:tab'])
const activeTab = computed({
  get: () => props.tab,
  set: value => emit('update:tab', value),
})
const tableTab = ref('people')
</script>

<template>
  <el-tabs v-model="activeTab" class="view-tabs">
    <el-tab-pane label="實體瀏覽" name="entities">
      <EntityBrowser :entities="entities" />
    </el-tab-pane>
    <el-tab-pane label="六張二元表" name="tables" lazy>
      <el-tabs v-model="tableTab" type="card">
        <el-tab-pane v-for="key in basicTableKeys" :key="key"
          :label="tableCatalog[key].title" :name="key" lazy>
          <BinaryTable :table="tables[key]" :title="tableCatalog[key].title"
            :row-axis="tableCatalog[key].row" :column-axis="tableCatalog[key].column"
            :relation="!!tableCatalog[key].relation" />
        </el-tab-pane>
      </el-tabs>
    </el-tab-pane>
  </el-tabs>
</template>

<style scoped>
.view-tabs :deep(> .el-tabs__header .el-tabs__item) { font-size: var(--text-sm); }
.view-tabs :deep(> .el-tabs__header) { margin-bottom: 24px; }
</style>
