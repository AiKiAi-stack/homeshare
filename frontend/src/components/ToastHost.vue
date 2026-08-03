<script setup lang="ts">
import { toasts } from '../toast'
</script>

<template>
  <Teleport to="body">
    <div class="toast-host" aria-live="polite">
      <TransitionGroup name="toast">
        <div v-for="t in toasts" :key="t.id" class="toast" :class="`toast-${t.type}`">
          {{ t.message }}
        </div>
      </TransitionGroup>
    </div>
  </Teleport>
</template>

<style scoped>
.toast-host {
  position: fixed;
  top: 0.8rem;
  left: 50%;
  transform: translateX(-50%);
  z-index: 200;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.4rem;
  pointer-events: none;
  width: min(92vw, 420px);
}
.toast {
  background: rgba(30, 34, 43, 0.96);
  border: 1px solid #2a2f3a;
  color: var(--text);
  padding: 0.55rem 0.9rem;
  border-radius: 12px;
  font-size: 0.85rem;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35);
  max-width: 100%;
  text-align: center;
}
.toast-success {
  border-color: rgba(62, 207, 142, 0.5);
  color: var(--ok);
}
.toast-error {
  border-color: rgba(255, 92, 92, 0.5);
  color: var(--danger);
}
.toast-enter-active,
.toast-leave-active {
  transition: all 0.2s ease;
}
.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translateY(-8px);
}
</style>
