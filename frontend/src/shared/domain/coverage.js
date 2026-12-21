const coverageLabels = {
  complete: '涵蓋完整',
  not_generated: '尚未生成',
  unknown: '涵蓋狀態未知',
}

export function coverageLabel(status) {
  return coverageLabels[status] ?? status
}
