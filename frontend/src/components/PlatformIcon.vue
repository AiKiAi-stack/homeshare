<script setup lang="ts">
import type { PlatformDef } from '../platforms'

const props = withDefaults(defineProps<{ platform: PlatformDef; size?: number }>(), {
  size: 24,
})
</script>

<template>
  <span
    v-if="platform.iconPath"
    class="picon svg-icon"
    :style="{ background: platform.iconBg, width: size + 'px', height: size + 'px' }"
    :title="platform.name"
  >
    <svg
      :width="Math.round(size * 0.62)"
      :height="Math.round(size * 0.62)"
      viewBox="0 0 24 24"
      :fill="platform.iconColor"
      aria-hidden="true"
    >
      <path :d="platform.iconPath" />
    </svg>
  </span>
  <span
    v-else
    class="picon letter-tile"
    :style="{ background: platform.brand.bg, width: size + 'px', height: size + 'px' }"
    :title="platform.name"
  >
    {{ platform.brand.letter }}
  </span>
</template>

<style scoped>
.picon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 10px;
  flex-shrink: 0;
  border: 1px solid var(--border-strong);
}
.letter-tile {
  font-weight: 700;
  color: var(--text);
}
</style>
