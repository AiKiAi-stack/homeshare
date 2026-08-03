import { onUnmounted, ref } from 'vue'
import { pb } from '../lib/pb'
import type { ContentRecord, ContentSource } from '../types'

export function useContents() {
  const items = ref<ContentRecord[]>([])
  const loading = ref(false)
  const error = ref('')

  async function fetchOne(id: string): Promise<ContentRecord> {
    const rec = (await pb.collection('contents').getOne(id, {
      expand: 'submitted_by',
    })) as unknown as ContentRecord
    return rec
  }

  async function load(): Promise<void> {
    loading.value = true
    error.value = ''
    try {
      const res = await pb.collection('contents').getList(1, 100, {
        sort: '-created',
        expand: 'submitted_by',
      })
      items.value = res.items as unknown as ContentRecord[]
    } catch (e) {
      error.value = (e as Error).message
    } finally {
      loading.value = false
    }
  }

  let unsub: (() => void) | undefined

  async function subscribe(): Promise<void> {
    try {
      unsub = await pb.collection('contents').subscribe('*', (e) => {
        const rec = e.record as unknown as ContentRecord
        if (e.action === 'create') {
          if (!items.value.some((i) => i.id === rec.id)) {
            void fetchOne(rec.id)
              .then((full) => items.value.unshift(full))
              .catch(() => {}) // 补充 expand 失败时静默，等待下次 load
          }
        } else if (e.action === 'update') {
          const idx = items.value.findIndex((i) => i.id === rec.id)
          if (idx >= 0) {
            // realtime 记录无 expand，保留旧的提交者信息
            items.value[idx] = {
              ...rec,
              expand: items.value[idx].expand ?? rec.expand,
            }
          }
        } else if (e.action === 'delete') {
          items.value = items.value.filter((i) => i.id !== rec.id)
        }
      })
    } catch {
      // realtime 不可用时静默降级为手动刷新（load 兜底）
    }
  }

  async function addLink(rawUrl: string, source: ContentSource): Promise<void> {
    const user = pb.authStore.model as { id: string } | null
    if (!user) throw new Error('请先登录')
    await pb.collection('contents').create({
      type: 'video',
      source,
      original_url: rawUrl,
      status: 'pending',
      submitted_by: user.id,
    })
  }

  async function remove(id: string): Promise<void> {
    await pb.collection('contents').delete(id)
  }

  /** 失败记录重试：复位为 pending 重新进入下载队列（仅本人/API 规则兜底） */
  async function retry(id: string): Promise<void> {
    await pb.collection('contents').update(id, { status: 'pending', error: '' })
  }

  onUnmounted(() => {
    unsub?.()
  })

  return { items, loading, error, load, subscribe, fetchOne, addLink, remove, retry }
}
