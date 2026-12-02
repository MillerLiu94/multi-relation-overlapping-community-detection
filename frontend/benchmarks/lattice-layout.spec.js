import { test } from '@playwright/test'
test('measure graph layout', async ({ page }) => {
 await page.goto('/')
 const results = await page.evaluate(async () => {
  const { Network } = await import('/node_modules/vis-network/standalone/esm/vis-network.js')
  const times = []
  for (const bits of [6, 8, 9]) {
   const count = 2 ** bits, nodes = Array.from({length: count}, (_, id) => ({ id, label: `概念 ${id}` }))
   const edges = nodes.flatMap(({id}) => Array.from({length:bits}, (_, bit) => id & (1 << bit) ? {from:id ^ (1 << bit),to:id} : null).filter(Boolean))
   const el = document.createElement('div'); document.body.appendChild(el)
   const start = performance.now()
   const graph = new Network(el, { nodes, edges }, { height:'400px', physics:false, layout:{hierarchical:{direction:'UD',sortMethod:'directed'}}, edges:{arrows:'to',smooth:false} })
   await new Promise(requestAnimationFrame); await new Promise(requestAnimationFrame)
   times.push({nodes:count, edges:edges.length, milliseconds:Math.round(performance.now()-start)})
   graph.destroy(); el.remove()
  }
  return times
 })
 console.log(JSON.stringify(results))
})
