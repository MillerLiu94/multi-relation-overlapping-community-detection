<script setup>
import { FullScreen, ZoomIn, ZoomOut } from '@element-plus/icons-vue'

defineProps({ showFit: Boolean })
defineEmits(['zoom', 'fit'])
</script>

<template>
  <div class="graph-navigation">
    <el-button-group role="group" aria-label="圖形縮放">
      <el-button :icon="ZoomIn" aria-label="放大" title="放大" @click="$emit('zoom', 1.25)" />
      <el-button :icon="ZoomOut" aria-label="縮小" title="縮小" @click="$emit('zoom', 0.8)" />
    </el-button-group>
    <el-button v-if="showFit" class="fit-button" :icon="FullScreen" @click="$emit('fit')">
      回到完整視野
    </el-button>
  </div>
</template>

<style scoped>
.graph-navigation { display: flex; align-items: center; gap: 8px; }
.graph-navigation :deep(.el-button) { min-width: 40px; min-height: 40px; }
.fit-button { font-weight: 600; }

@media (max-width: 420px) {
  .graph-navigation { width: 100%; justify-content: space-between; }
  .fit-button { flex: 1; }
}
</style>
