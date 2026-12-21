import { onScopeDispose, ref, shallowRef } from 'vue'
import { errorMessage } from '../http/client'

export function useLatestRequest() {
  const data = shallowRef(null)
  const error = ref('')
  const loading = ref(false)
  let version = 0

  async function load(read) {
    const current = ++version
    loading.value = true
    error.value = ''
    try {
      const value = await read()
      if (current !== version) return
      data.value = value
      return value
    } catch (failure) {
      if (current === version) error.value = errorMessage(failure)
    } finally {
      if (current === version) loading.value = false
    }
  }

  function clear() {
    version++
    data.value = null
    error.value = ''
    loading.value = false
  }

  onScopeDispose(() => { version++ })
  return { data, error, loading, load, clear }
}
