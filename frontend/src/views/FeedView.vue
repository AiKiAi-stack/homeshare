<script setup lang="ts">
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import type { ContentRecord } from '../types'
import { useContents } from '../composables/useContents'
import { useAuth } from '../composables/useAuth'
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
  } catch (e) {
    window.alert(`删除失败：${(e as Error).message}`)
  }
}

async function onRetry(rec: ContentRecord) {
  try {
    await retry(rec.id)
  } catch (e) {
    window.alert(`重试失败：${(e as Error).message}`)
  }
}
</script>

<template>
  <section>
    <div v-if="error" class="banner">
      <span>加载失败：{{ error }}</span>
      <button @click="load">重试</button>
    </div>

    <div v-if="loading && items.length === 0" class="empty muted">加载中…</div>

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
</style>
