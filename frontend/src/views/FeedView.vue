<script setup lang="ts">
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import type { ContentRecord } from '../types'
import { useContents } from '../composables/useContents'
import { useAuth } from '../composables/useAuth'
import { toast } from '../toast'
import ContentCard from '../components/ContentCard.vue'

const router = useRouter()
const { items, loading, error, load, subscribe, remove, retry } = useContents()
const { currentUser } = useAuth()

onMounted(async () => {
  await load()
  await subscribe()
})

function isOwn(rec: ContentRecord): boolean {
  return !!currentUser.value && currentUser.value.id === rec.submitted_by
}

async function onRemove(rec: ContentRecord) {
  if (!window.confirm(`删除「${rec.title || '这条内容'}」？`)) return
  try {
    await remove(rec.id)
    toast('已删除', 'success')
  } catch (e) {
    toast(`删除失败：${(e as Error).message}`, 'error')
  }
}

async function onRetry(rec: ContentRecord) {
  try {
    await retry(rec.id)
    toast('已重新加入下载队列', 'success')
  } catch (e) {
    toast(`重试失败：${(e as Error).message}`, 'error')
  }
}
</script>

<template>
  <section>
    <div v-if="error" class="banner">
      <span>加载失败：{{ error }}</span>
      <button @click="load">重试</button>
    </div>

    <div v-if="loading && items.length === 0" class="grid" aria-busy="true">
      <div v-for="n in 6" :key="n" class="skeleton card">
        <div class="skeleton-thumb" />
        <div class="skeleton-body">
          <div class="skeleton-line w70" />
          <div class="skeleton-line w40" />
        </div>
      </div>
    </div>

    <div v-else-if="items.length === 0" class="empty">
      <p class="muted">这里还是空的。</p>
      <p class="muted">存一条视频链接，全家的设备立刻都能看到。</p>
      <button class="primary" @click="router.push('/add')">存第一条</button>
    </div>

    <div v-else class="grid">
      <ContentCard
        v-for="rec in items"
        :key="rec.id"
        :record="rec"
        :own="isOwn(rec)"
        @open="(r) => router.push(`/watch/${r.id}`)"
        @remove="onRemove"
        @retry="onRetry"
      />
    </div>
  </section>
</template>

<style scoped>
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
  gap: 0.8rem;
}
.empty {
  text-align: center;
  padding: 4rem 1rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.5rem;
}
.empty p {
  margin: 0;
  font-size: 0.9rem;
}
.banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  background: rgba(255, 92, 92, 0.1);
  color: var(--danger);
  border-radius: var(--radius);
  padding: 0.6rem 0.8rem;
  margin-bottom: 0.8rem;
  font-size: 0.85rem;
}
/* 骨架屏 */
.skeleton {
  pointer-events: none;
}
.skeleton-thumb {
  aspect-ratio: 16 / 9;
  background: linear-gradient(100deg, var(--panel-2) 40%, var(--panel-3) 50%, var(--panel-2) 60%);
  background-size: 200% 100%;
  animation: shimmer 1.4s infinite;
}
.skeleton-body {
  padding: 0.7rem 0.8rem 0.85rem;
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}
.skeleton-line {
  height: 0.8rem;
  border-radius: 6px;
  background: linear-gradient(100deg, var(--panel-2) 40%, var(--panel-3) 50%, var(--panel-2) 60%);
  background-size: 200% 100%;
  animation: shimmer 1.4s infinite;
}
.w70 {
  width: 70%;
}
.w40 {
  width: 40%;
}
@keyframes shimmer {
  0% {
    background-position: 100% 0;
  }
  100% {
    background-position: -100% 0;
  }
}
</style>
