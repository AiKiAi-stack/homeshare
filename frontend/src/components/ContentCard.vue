<script setup lang="ts">
import { computed } from 'vue'
import type { ContentRecord } from '../types'
import { formatTime, isNeedsCookieError } from '../types'
import { platformById } from '../platforms'
import type { PlatformDef } from '../platforms'
import { fileUrl } from '../lib/pb'
import StatusBadge from './StatusBadge.vue'
import PlatformIcon from './PlatformIcon.vue'

const props = defineProps<{
  record: ContentRecord
  own: boolean
}>()

const emit = defineEmits<{
  open: [record: ContentRecord]
  remove: [record: ContentRecord]
  retry: [record: ContentRecord]
  configure: [record: ContentRecord]
}>()

const platform = computed<PlatformDef | undefined>(
  () => platformById(props.record.source),
)

function needsCookie(): boolean {
  return isNeedsCookieError(props.record.error)
}
</script>

<template>
  <article class="card content-card" @click="emit('open', record)">
    <div class="thumb">
      <span v-if="platform" class="platform-badge">
        <PlatformIcon :platform="platform" :size="18" />
        <span>{{ platform.label }}</span>
      </span>
      <img v-if="record.poster" :src="fileUrl(record, 'poster')" alt="" loading="lazy" />
      <div v-else class="thumb-fallback">
        <span>{{ platform?.label ?? '其他' }}</span>
      </div>
      <div class="thumb-veil" aria-hidden="true" />
      <div class="play-btn" aria-hidden="true">
        <svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor">
          <path d="M8 6.5 17 12 8 17.5z" />
        </svg>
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
      <div v-else-if="needsCookie() && record.error" class="error">
        {{ record.error }}
      </div>
      <div class="actions">
        <button
          v-if="needsCookie()"
          class="cookie"
          @click.stop="emit('configure', record)"
        >配置平台 cookie</button>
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
  background: linear-gradient(180deg, var(--panel) 0%, #10131a 100%);
}
.content-card:hover {
  border-color: rgba(124, 108, 255, 0.45);
  transform: translateY(-2px);
  box-shadow:
    0 8px 30px rgba(0, 0, 0, 0.45),
    0 0 0 1px rgba(124, 108, 255, 0.12);
}
.thumb {
  position: relative;
  aspect-ratio: 16 / 9;
  background: linear-gradient(135deg, var(--gradient-soft), var(--panel-2));
  overflow: hidden;
}
.platform-badge {
  position: absolute;
  top: 10px;
  left: 10px;
  z-index: 2;
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.2rem 0.55rem 0.2rem 0.25rem;
  border-radius: 999px;
  background: rgba(10, 12, 18, 0.62);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  border: 1px solid rgba(255, 255, 255, 0.1);
  font-size: 0.7rem;
  font-weight: 600;
  color: #fff;
}
.thumb img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
  transition: transform 0.35s ease;
}
.content-card:hover .thumb img {
  transform: scale(1.04);
}
.thumb-fallback {
  width: 100%;
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--text-dim);
  font-size: 0.9rem;
  font-weight: 600;
}
.thumb-veil {
  position: absolute;
  inset: 0;
  background: linear-gradient(180deg, transparent 40%, rgba(10, 12, 18, 0.55) 100%);
  opacity: 0;
  transition: opacity 0.25s ease;
}
.content-card:hover .thumb-veil {
  opacity: 1;
}
.play-btn {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0;
  transition: opacity 0.25s ease;
}
.content-card:hover .play-btn {
  opacity: 1;
}
.play-btn svg {
  width: 46px;
  height: 46px;
  padding: 11px 13px;
  border-radius: 50%;
  color: #fff;
  background: var(--gradient);
  box-shadow: 0 6px 24px rgba(124, 108, 255, 0.5);
}
.thumb-meta {
  position: absolute;
  left: 10px;
  bottom: 10px;
}
.body {
  padding: 0.75rem 0.85rem 0.9rem;
}
.title {
  margin: 0 0 0.35rem;
  font-size: 0.95rem;
  font-weight: 650;
  letter-spacing: -0.01em;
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
  background: rgba(79, 157, 255, 0.14);
  color: var(--accent-2);
}
.cookie {
  padding: 0.2rem 0.7rem;
  font-size: 0.72rem;
  border-radius: 8px;
  background: rgba(251, 191, 36, 0.14);
  color: var(--warn);
}
.remove {
  position: absolute;
  top: 10px;
  right: 10px;
  width: 30px;
  height: 30px;
  padding: 0;
  border-radius: 9px;
  background: rgba(10, 12, 18, 0.6);
  backdrop-filter: blur(8px);
  color: #fff;
  font-size: 0.85rem;
}
</style>
