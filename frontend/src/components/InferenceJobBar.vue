<script setup>
import { computed } from 'vue'
import {
  formatInferenceTime, inferenceModeLabels as modeLabels,
  inferenceStatusLabels as statusLabels, shortVersion,
} from '../inferenceLabels'

const props = defineProps({
  jobs: { type: Array, required: true },
  selected: { type: String, default: '' },
  selectedJob: { type: Object, default: null },
  replaying: Boolean,
})
defineEmits(['update:selected', 'refresh', 'cancel', 'replay'])

const running = computed(() => ['waiting', 'running'].includes(props.selectedJob?.status))
const completed = computed(() => props.selectedJob?.status === 'completed')
const jobMeta = computed(() => {
  const job = props.selectedJob
  if (!job) return []
  return [
    `#${job.id.slice(0, 8)}`,
    modeLabels[job.mode],
    job.created_at ? formatInferenceTime(job.created_at) : '',
    job.data_version ? `資料版本 ${shortVersion(job.data_version)}` : '',
  ].filter(Boolean)
})

function jobOptionLabel(job) {
  return [formatInferenceTime(job.created_at), modeLabels[job.mode],
    job.id?.slice(0, 8), statusLabels[job.status]].filter(Boolean).join(' · ')
}
</script>

<template>
  <section class="job-bar" aria-label="推論工作列">
    <div class="job-bar-head">
      <span class="job-label">目前工作</span>
      <div class="job-actions">
        <el-button text @click="$emit('refresh')">重新整理工作</el-button>
        <el-button v-if="running" text :disabled="selectedJob.cancellation_requested"
          @click="$emit('cancel')">
          {{ selectedJob.cancellation_requested ? '正在取消…' : '取消工作' }}
        </el-button>
        <el-button v-if="completed" text :loading="replaying" @click="$emit('replay')">重跑此工作</el-button>
      </div>
    </div>
    <el-select v-if="jobs.length" :model-value="selected" aria-label="推論工作"
      class="job-select" @update:model-value="value => $emit('update:selected', value)">
      <el-option v-for="job in jobs" :key="job.id" :value="job.id" :label="jobOptionLabel(job)" />
    </el-select>
    <p v-else class="job-empty">尚無推論工作，先按「開始新推論」。</p>
    <p v-if="selectedJob" role="status" aria-live="polite" class="job-status">
      <span class="status-badge" :class="selectedJob.status">
        {{ statusLabels[selectedJob.status] || selectedJob.status }}
      </span>
      <span v-if="selectedJob.reason">{{ selectedJob.reason }}</span>
    </p>
    <p v-if="jobMeta.length" class="job-meta">
      <span v-for="(item, index) in jobMeta" :key="item">
        <span v-if="index" aria-hidden="true"> · </span>{{ item }}
      </span>
    </p>
  </section>
</template>

<style scoped>
.job-bar {
  display: grid; gap: var(--space-3); margin-bottom: 0;
  padding: var(--space-4);
  border: 0; border-radius: 10px; background: var(--page);
}
@media (max-width: 620px) {
  .job-bar { padding: var(--space-3); }
}
.job-bar-head { display: flex; align-items: center; justify-content: space-between; gap: .5rem; flex-wrap: wrap; }
.job-label { color: var(--muted); font-size: var(--text-sm); font-weight: 600; }
.job-actions { display: flex; gap: .4rem; flex-wrap: wrap; }
.job-actions .el-button + .el-button { margin-left: 0; }
.job-select { width: min(100%, 44rem); }
.job-status { display: flex; align-items: center; gap: .5rem; flex-wrap: wrap; margin: 0; }
.status-badge {
  display: inline-flex; align-items: center; gap: 5px; padding: 1px 8px;
  border-radius: 999px; font-size: var(--text-xs); font-weight: 600;
}
.status-badge::before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: currentColor; }
.status-badge.waiting { color: #41566b; background: #e9eef2; }
.status-badge.running { color: #7a5200; background: #fdf1d9; }
.status-badge.completed { color: #1f6b4a; background: #e5f3ec; }
.status-badge.cancelled { color: #4f5b66; background: #eef1f3; }
.status-badge.failed { color: #8f2f2f; background: #fbe9e9; }
.job-meta { margin: 0; color: var(--muted); font-size: var(--text-sm); }
.job-empty { margin: 0; color: var(--muted); font-size: var(--text-sm); }
</style>
