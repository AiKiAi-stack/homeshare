<script setup lang="ts">
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useProbeStatus } from '../composables/useProbeStatus'
import type { ServiceLevel } from '../status'

const router = useRouter()
const { aggregate, load, subscribe } = useProbeStatus()

const LABEL: Record<ServiceLevel, string> = {
  ok: '服务正常',
  warn: '部分平台异常',
  danger: '解析服务异常',
}

onMounted(async () => {
  await load()
  await subscribe()
})

function open() {
  void router.push('/status')
}
</script>

<template>
  <button v-if="aggregate" class="dot" :class="`dot-${aggregate}`" @click="open" :title="LABEL[aggregate]">
    <span class="pulse" aria-hidden="true" />
    <span class="txt">{{ LABEL[aggregate] }}</span>
  </button>
</template>

<style scoped>
.dot {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.35rem 0.7rem;
  border-radius: 999px;
  background: rgba(18, 21, 29, 0.6);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  border: 1px solid rgba(255, 255, 255, 0.08);
}
.dot .txt {
  font-size: 0.72rem;
  font-weight: 600;
}
.pulse {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  display: block;
}
.dot-ok {
  color: var(--ok);
  border-color: rgba(52, 211, 153, 0.3);
}
.dot-ok .pulse {
  background: var(--ok);
  box-shadow: 0 0 0 0 rgba(52, 211, 153, 0.45);
  animation: pulse 2s infinite;
}
.dot-warn {
  color: var(--warn);
  border-color: rgba(251, 191, 36, 0.3);
}
.dot-warn .pulse {
  background: var(--warn);
}
.dot-danger {
  color: var(--danger);
  border-color: rgba(255, 92, 122, 0.3);
}
.dot-danger .pulse {
  background: var(--danger);
  box-shadow: 0 0 0 0 rgba(255, 92, 122, 0.45);
  animation: pulse 1.4s infinite;
}
@keyframes pulse {
  0% {
    box-shadow: 0 0 0 0 currentColor;
  }
  70% {
    box-shadow: 0 0 0 6px transparent;
  }
  100% {
    box-shadow: 0 0 0 0 transparent;
  }
}
</style>
