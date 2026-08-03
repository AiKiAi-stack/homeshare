<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { pb, fileUrl } from '../lib/pb'
import { useAuth } from '../composables/useAuth'
import { toast } from '../toast'
import { SOURCE_LABEL, STATUS_LABEL, formatTime } from '../types'
import type { ContentRecord } from '../types'

const route = useRoute()
const router = useRouter()
const { currentUser } = useAuth()

const record = ref<ContentRecord | null>(null)
const notFound = ref(false)
let unsub: (() => void) | undefined

async function fetchRecord(): Promise<void> {
  try {
    record.value = (await pb.collection('contents').getOne(route.params.id as string, {
      expand: 'submitted_by',
    })) as unknown as ContentRecord
  } catch {
    notFound.value = true
  }
}

onMounted(async () => {
  await fetchRecord()
  // realtime：下载状态变化（pending→downloading→ready）实时刷新，无需手动刷新
  try {
    unsub = await pb.collection('contents').subscribe(route.params.id as string, () => {
      void fetchRecord()
    })
  } catch {
    // realtime 不可用时降级为静默（页面刷新兜底）
  }
})

onUnmounted(() => {
  unsub?.()
})

async function onRemove() {
  if (!record.value) return
  if (!window.confirm(`删除「${record.value.title || '这条内容'}」？`)) return
  try {
    await pb.collection('contents').delete(record.value.id)
    toast('已删除', 'success')
    router.push('/')
  } catch (e) {
    toast(`删除失败：${(e as Error).message}`, 'error')
  }
}

async function onRetry() {
  if (!record.value) return
  try {
    await pb.collection('contents').update(record.value.id, { status: 'pending', error: '' })
    toast('已重新加入下载队列', 'success')
  } catch (e) {
    toast(`重试失败：${(e as Error).message}`, 'error')
  }
}
</script>

<template>
  <section v-if="notFound" class="empty muted">内容不存在或已被删除</section>

  <section v-else-if="record" class="watch">
    <button class="back" @click="router.back()">← 返回</button>

    <h1 class="title">{{ record.title || '未命名' }}</h1>
    <div class="meta muted">
      <span>{{ SOURCE_LABEL[record.source] ?? record.source }}</span>
      <span>·</span>
      <span>{{ STATUS_LABEL[record.status] }}</span>
      <span>·</span>
      <span>{{ record.expand?.submitted_by?.email ?? '—' }}</span>
      <span>·</span>
      <span>{{ formatTime(record.created) }}</span>
    </div>

    <div v-if="record.status === 'ready' && record.video_file" class="player card">
      <video
        :src="fileUrl(record, 'video_file')"
        controls
        playsinline
        preload="metadata"
        :poster="record.poster ? fileUrl(record, 'poster') : undefined"
      />
    </div>

    <div v-else-if="record.status === 'link_only'" class="card placeholder">
      <p class="muted">解析失败，已降级为原始链接（点开跳原站）。</p>
      <a :href="record.original_url" target="_blank" rel="noopener">前往原站观看 ↗</a>
    </div>

    <div v-else-if="record.status === 'failed'" class="card placeholder">
      <p class="muted">下载失败。</p>
      <p v-if="record.error" class="error">{{ record.error }}</p>
      <a :href="record.original_url" target="_blank" rel="noopener">打开原始链接 ↗</a>
      <button
        v-if="currentUser?.id === record.submitted_by"
        class="danger"
        @click="onRetry"
      >重新下载</button>
    </div>

    <div v-else class="card placeholder">
      <p class="muted">{{ STATUS_LABEL[record.status] }}，稍等片刻会自动更新…</p>
    </div>

    <p class="muted src-url">{{ record.original_url }}</p>

    <button
      v-if="currentUser?.id === record.submitted_by"
      class="danger"
      @click="onRemove"
    >删除</button>
  </section>
</template>

<style scoped>
.watch {
  display: flex;
  flex-direction: column;
  gap: 0.8rem;
}
.back {
  align-self: flex-start;
  background: none;
  padding: 0.3rem 0;
  color: var(--text-dim);
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
}
.back:hover {
  color: var(--text);
}
.title {
  margin: 0;
  font-size: 1.35rem;
  font-weight: 750;
  letter-spacing: -0.02em;
  line-height: 1.35;
  color: var(--text);
}
.meta {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
  font-size: 0.8rem;
}
.player {
  border-radius: 20px;
  overflow: hidden;
  background: #000;
  border-color: var(--border-strong);
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.5);
}
.player video {
  width: 100%;
  display: block;
  background: #000;
  aspect-ratio: 16 / 9;
  object-fit: contain;
}
.placeholder {
  padding: 1.5rem;
  text-align: center;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  align-items: center;
}
.placeholder p {
  margin: 0;
  font-size: 0.9rem;
}
.error {
  color: var(--danger);
}
.src-url {
  font-size: 0.75rem;
  word-break: break-all;
}
.danger {
  align-self: flex-start;
  background: rgba(255, 92, 122, 0.14);
  color: var(--danger);
}
</style>
