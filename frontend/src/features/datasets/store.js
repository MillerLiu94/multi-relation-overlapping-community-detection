import { computed, ref, shallowRef } from 'vue'
import { defineStore } from 'pinia'
import { listDatasets, readDataset, readGraph, readTables } from './api'
import { errorMessage } from '../../shared/http/client'
import { useLatestRequest } from '../../shared/request/useLatestRequest'

export const useDatasets = defineStore('datasets', () => {
  const items = shallowRef([])
  const selected = ref(null)
  const listing = ref(false)
  const listError = ref('')
  const workspace = useLatestRequest()
  const loading = computed(() => listing.value || workspace.loading.value)
  const error = computed(() => listError.value || workspace.error.value)

  async function loadList() {
    listing.value = true
    try { items.value = await listDatasets() }
    finally { listing.value = false }
  }

  function open(id) {
    selected.value = id
    listError.value = ''
    workspace.clear()
    if (id === null) return
    return workspace.load(async () => {
      const [dataset, tables, graph] = await Promise.all([
        readDataset(id), readTables(id), readGraph(id),
      ])
      return { dataset, tables, graph }
    })
  }

  async function refresh() {
    listError.value = ''
    try {
      await loadList()
      const current = items.value.find(item => item.id === selected.value)
      if (!current || !workspace.data.value) await open(current?.id ?? items.value[0]?.id ?? null)
    } catch (failure) {
      listError.value = errorMessage(failure)
    }
  }

  async function openCreated(id) {
    let refreshError = ''
    try { await loadList() }
    catch (failure) { refreshError = errorMessage(failure) }
    await open(id)
    return refreshError
  }

  return { items, selected, workspace: workspace.data, loading, error,
    open, refresh, openCreated }
})
