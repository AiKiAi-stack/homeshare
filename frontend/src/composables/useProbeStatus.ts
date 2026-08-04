import { computed, onUnmounted, ref } from 'vue'
import { pb } from '../lib/pb'
import type { ProbeRun } from '../status'
import { aggregateStatus } from '../status'

/** probe_runs 实时订阅：探针一变，角标/状态页即时更新 */
export function useProbeStatus() {
  const probeRuns = ref<ProbeRun[]>([])
  const loading = ref(false)

  const aggregate = computed(() => aggregateStatus(probeRuns.value))

  async function load(): Promise<void> {
    loading.value = true
    try {
      const res = await pb.collection('probe_runs').getFullList({
        sort: '-created',
      })
      probeRuns.value = res as unknown as ProbeRun[]
    } catch {
      // 探针集合不可用时静默（旧版本后端无此集合）
    } finally {
      loading.value = false
    }
  }

  let unsub: (() => void) | undefined

  async function subscribe(): Promise<void> {
    try {
      unsub = await pb.collection('probe_runs').subscribe('*', (e) => {
        const rec = e.record as unknown as ProbeRun
        if (e.action === 'create' || e.action === 'update') {
          const idx = probeRuns.value.findIndex((r) => r.id === rec.id)
          if (idx >= 0) probeRuns.value[idx] = rec
          else probeRuns.value.unshift(rec)
        } else if (e.action === 'delete') {
          probeRuns.value = probeRuns.value.filter((r) => r.id !== rec.id)
        }
      })
    } catch {
      // realtime 不可用时静默降级为手动刷新（load 兜底）
    }
  }

  onUnmounted(() => {
    unsub?.()
  })

  return { probeRuns, loading, aggregate, load, subscribe }
}
