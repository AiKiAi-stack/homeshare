<script setup lang="ts">
import type { ContentRecord } from '../types'
import { SOURCE_LABEL, formatTime } from '../types'
import { fileUrl } from '../lib/pb'
import StatusBadge from './StatusBadge.vue'

defineProps<{
  record: ContentRecord
  own: boolean
}>()

const emit = defineEmits<{
  open: [record: ContentRecord]
  remove: [record: ContentRecord]
  retry: [record: ContentRecord]
}>()
</script>

<template>
  <article class="card content-card" @click="emit('open', record)">
    <div class="thumb">
      <img v-if="record.poster" :src="fileUrl(record, 'poster')" alt="" loading="lazy" />
      <div v-else class="thumb-fallback">
        <span>{{ SOURCE_LABEL[record.source] ?? record.source }}</span>
      </div>
      <div class="thumb-meta">
        <StatusBadge :status="record.status" />
      </div>
    </div>
    <div class="body">
      <h3 class="title">{{ record.title || '未命名' }}</h3>
      <div class="meta muted">
        <span>{{ record.expand?.submitted_by?.email ?? '—' }}</span>
        <span>·</span>
        <span>{{ formatTime(record.created) }}</span>
      </div>
      <div v-if="record.status === 'failed' && record.error" class="error">
        {{ record.error }}
      </div>
      <div class="actions">
        <button
          v-if="own && record.status === 'failed'"
          class="retry"
          @click.stop="emit('retry', record)"
        >重试</button>
      </div>
    </div>
    <button
      v-if="own"
      class="remove"
      title="删除"
      @click.stop="emit('remove', record)"
    >✕</button>
  </article>
</template>

<style scoped>
.content-card {
  position: relative;
  cursor: pointer;
  display: flex;
  flex-direction: column;
}
.content-card:hover {
  border-color: var(--border-strong);
  transform: translateY(-1px);
}
.thumb {
  position: relative;
  aspect-ratio: 16 / 9;
  background: var(--panel-2);
}
.thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
.thumb-fallback {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-dim);
  font-size: 0.9rem;
}
.thumb-meta {
  position: absolute;
  left: 8px;
  bottom: 8px;
}
.body {
  padding: 0.7rem 0.8rem 0.85rem;
}
.title {
  margin: 0 0 0.3rem;
  font-size: 0.95rem;
  font-weight: 600;
  line-height: 1.35;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
.meta {
  display: flex;
  gap: 0.4rem;
  font-size: 0.75rem;
}
.error {
  margin-top: 0.4rem;
  font-size: 0.72rem;
  color: var(--danger);
  word-break: break-all;
}
.actions {
  margin-top: 0.4rem;
}
.retry {
  padding: 0.2rem 0.7rem;
  font-size: 0.72rem;
  border-radius: 8px;
  background: rgba(79, 124, 255, 0.14);
  color: var(--accent-2);
}
.remove {
  position: absolute;
  top: 8px;
  right: 8px;
  width: 30px;
  height: 30px;
  padding: 0;
  border-radius: 8px;
  background: rgba(15, 17, 21, 0.72);
  color: #fff;
  font-size: 0.85rem;
}
</style>
