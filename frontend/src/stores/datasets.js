import { defineStore } from 'pinia'
import { listDatasets, deleteDataset, readDataset, readTables, readGraph } from '../api'

export const useDatasets = defineStore('datasets', {
  state: () => ({ items: [], selected: null, detail: null, tables: null, graph: null }),
  actions: {
    async refresh() { this.items = await listDatasets() },
    async deleteMany(ids) {
      const deleted = [], failed = []
      for (const id of ids) {
        try { await deleteDataset(id); deleted.push(id) }
        catch (error) { failed.push({ id, error }) }
      }
      await this.refresh()
      return { deleted, failed }
    },
    async open(id) {
      this.selected = id
      const [detail, tables, graph] = await Promise.all([
        readDataset(id), readTables(id), readGraph(id),
      ])
      this.detail = detail
      this.tables = tables
      this.graph = graph
    },
  },
})
