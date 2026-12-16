export const validationLabels = {
  loading: '讀取中',
  unknown: '狀態未知',
  unchecked: '尚未檢查',
  failed: '未通過',
  passed: '已通過',
}

export const inferenceLabels = {
  loading: '讀取中',
  unknown: '狀態未知',
  idle: '未開始',
  active: '進行中',
  done: '已完成',
  incomplete: '未完成',
}

export const latticeLabels = {
  loading: '讀取中',
  unknown: '狀態未知',
  'needs-validation': '需先通過檢查',
  available: '可建立',
  building: '建立中',
  built: '已建立',
  stale: '需重建',
}

export function validationStatus(validation) {
  if (!validation?.latest) return 'unchecked'
  return validation.latest.passed ? 'passed' : 'failed'
}

export function inferenceStatus(jobs = []) {
  if (jobs.some(job => ['waiting', 'running'].includes(job.status))) return 'active'
  if (jobs.some(job => job.status === 'completed')) return 'done'
  return jobs.length ? 'incomplete' : 'idle'
}

export function latticeStatus({ validation, lattices, jobs = [] }) {
  if (!validation?.latest?.passed) return 'needs-validation'
  if (jobs.some(job => ['waiting', 'running'].includes(job.status))) return 'building'
  if (lattices?.version === validation.current_version) return 'built'
  if (lattices) return 'stale'
  return 'available'
}

export const railTones = {
  validation: {
    loading: 'muted', unknown: 'muted', unchecked: 'muted', failed: 'danger', passed: 'success',
  },
  inference: {
    loading: 'muted', unknown: 'muted', idle: 'muted', active: 'active', done: 'success', incomplete: 'warning',
  },
  lattice: {
    loading: 'muted', unknown: 'muted', 'needs-validation': 'muted', available: 'ready',
    building: 'active', built: 'success', stale: 'warning',
  },
}
