<script setup>
defineProps({ relationships: { type: Array, required: true } })
</script>

<template>
  <section aria-label="共同參與證據">
    <details class="evidence-details">
      <summary>共同參與證據（{{ relationships.length }} 組）</summary>
      <p v-if="!relationships.length">沒有符合規則的共同參與配對</p>
      <el-table v-else :data="relationships" aria-label="共同參與證據清單">
        <el-table-column label="規則" width="150">
          <template #default="{ row }">{{ row.rule }} · {{ row.rule === 'R1' ? '共同修課' : '共同社團' }}</template>
        </el-table-column>
        <el-table-column label="人物配對" min-width="250">
          <template #default="{ row }">
            <span v-for="(person, index) in row.people" :key="person.id">
              {{ index ? '、' : '' }}{{ person.label }} <code>{{ person.id }}</code>
            </span>
          </template>
        </el-table-column>
        <el-table-column label="正式 RDF 屬性" min-width="220">
          <template #default="{ row }"><code>{{ row.property }}</code></template>
        </el-table-column>
        <el-table-column label="全部共同證據" min-width="250">
          <template #default="{ row }">
            <span v-for="(item, index) in row.evidence" :key="item.id">
              {{ index ? '、' : '' }}{{ item.label }} <code>{{ item.id }}</code>
            </span>
          </template>
        </el-table-column>
      </el-table>
    </details>
  </section>
</template>

<style scoped>
.evidence-details { margin-block: 0; }
.evidence-details summary { cursor: pointer; font-weight: 600; width: fit-content; }
.evidence-details p { margin: 0; font-size: var(--text-sm); }
</style>
