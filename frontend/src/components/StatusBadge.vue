<script setup lang="ts">
import { computed } from 'vue'
import type { ContentStatus } from '../types'
import { STATUS_LABEL } from '../types'

const props = defineProps<{ status: ContentStatus }>()

const cls = computed(() => `badge badge-${props.status}`)
</script>

<template>
  <span :class="cls">{{ STATUS_LABEL[status] }}</span>
</template>

<style scoped>
.badge {
  display: inline-block;
  font-size: 0.72rem;
  font-weight: 600;
  padding: 0.18rem 0.6rem;
  border-radius: 999px;
  background: rgba(18, 21, 29, 0.6);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  border: 1px solid rgba(255, 255, 255, 0.08);
  color: var(--text-dim);
  white-space: nowrap;
}
.badge-ready {
  background: rgba(52, 211, 153, 0.16);
  border-color: rgba(52, 211, 153, 0.3);
  color: var(--ok);
}
.badge-pending,
.badge-downloading {
  background: rgba(251, 191, 36, 0.14);
  border-color: rgba(251, 191, 36, 0.28);
  color: var(--warn);
}
.badge-failed {
  background: rgba(255, 92, 122, 0.14);
  border-color: rgba(255, 92, 122, 0.28);
  color: var(--danger);
}
.badge-link_only {
  background: rgba(79, 157, 255, 0.14);
  border-color: rgba(79, 157, 255, 0.28);
  color: var(--accent-2);
}
</style>
