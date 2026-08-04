<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import type { ContentRecord } from '../types'
import { useContents } from '../composables/useContents'
import { useAuth } from '../composables/useAuth'
import { usePlatformCookies } from '../composables/usePlatformCookies'
import { toast } from '../toast'
import { platformById } from '../platforms'
import type { PlatformDef } from '../platforms'
import ContentCard from '../components/ContentCard.vue'
import CookieDialog from '../components/CookieDialog.vue'

const router = useRouter()
const { items, loading, error, load, subscribe, remove, retry } = useContents()
const { currentUser } = useAuth()
const cookies = usePlatformCookies()
const cookieTarget = ref<PlatformDef | null>(null)
const cookieRecord = ref<ContentRecord | null>(null)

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

function onConfigure(rec: ContentRecord) {
  cookieTarget.value = platformById(rec.source) ?? null
  cookieRecord.value = rec
}

async function onCookieSave(cookie: string) {
  const platform = cookieTarget.value
  const rec = cookieRecord.value
  if (!platform) return
  try {
    await cookies.setCookie(platform.id, cookie)
    cookieTarget.value = null
    cookieRecord.value = null
    // cookie 全家共用；本人记录配置后自动重试
    if (rec && isOwn(rec)) {
      toast(`已保存 ${platform.name} cookie，正在重试`, 'success')
      await onRetry(rec)
    } else {
      toast(`已保存 ${platform.name} cookie`, 'success')
    }
  } catch {
    // setCookie 内部已 toast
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
        @configure="onConfigure"
      />
    </div>
  </section>

  <CookieDialog :platform="cookieTarget" @close="cookieTarget = null" @save="onCookieSave" />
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
