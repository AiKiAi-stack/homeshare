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
  padding: 0.15rem 0.55rem;
  border-radius: 999px;
  background: var(--panel-2);
  color: var(--text-dim);
  white-space: nowrap;
}
.badge-ready {
  background: rgba(62, 207, 142, 0.16);
  color: var(--ok);
}
.badge-pending,
.badge-downloading {
  background: rgba(245, 185, 66, 0.14);
  color: var(--warn);
}
.badge-failed {
  background: rgba(255, 92, 92, 0.14);
  color: var(--danger);
}
.badge-link_only {
  background: rgba(79, 124, 255, 0.14);
  color: var(--accent-2);
}
</style>
