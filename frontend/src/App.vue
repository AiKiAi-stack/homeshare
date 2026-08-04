<script setup lang="ts">
import { useRouter } from 'vue-router'
import { useAuth } from './composables/useAuth'
import { loginDialogOpen } from './ui'
import LoginDialog from './components/LoginDialog.vue'
import ToastHost from './components/ToastHost.vue'
import ServiceDot from './components/ServiceDot.vue'

const router = useRouter()
const { isLoggedIn, currentUser, logout } = useAuth()
</script>

<template>
  <header class="topbar">
    <button class="logo" @click="router.push('/')">
      <svg
        class="logo-mark"
        viewBox="0 0 24 24"
        width="24"
        height="24"
        fill="none"
        stroke="url(#hs-logo-grad)"
        stroke-width="2"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      >
        <defs>
          <linearGradient id="hs-logo-grad" x1="4" y1="4" x2="20" y2="20" gradientUnits="userSpaceOnUse">
            <stop stop-color="#7c6cff" />
            <stop offset="1" stop-color="#4f9dff" />
          </linearGradient>
        </defs>
        <rect x="3" y="3" width="18" height="18" rx="5.5" />
        <path d="M10 8.6 15 12l-5 3.4z" fill="url(#hs-logo-grad)" stroke="none" />
      </svg>
      <span>homeshare</span>
    </button>
    <div class="right">
      <ServiceDot />
      <button class="primary add-btn" @click="router.push('/add')">
        <svg
          viewBox="0 0 16 16"
          width="14"
          height="14"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          aria-hidden="true"
        >
          <path d="M8 3v10M3 8h10" />
        </svg>
        <span>存链接</span>
      </button>
      <template v-if="isLoggedIn">
        <span class="muted user">{{ currentUser?.email }}</span>
        <button @click="logout">退出</button>
      </template>
      <button v-else @click="loginDialogOpen = true">登录</button>
    </div>
  </header>

  <main>
    <RouterView />
  </main>

  <LoginDialog />
  <ToastHost />
</template>

<style scoped>
.topbar {
  position: sticky;
  top: 0;
  z-index: 50;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
  padding: 0.8rem 1rem;
  background: var(--glass);
  backdrop-filter: blur(18px) saturate(1.4);
  -webkit-backdrop-filter: blur(18px) saturate(1.4);
  border-bottom: 1px solid var(--border);
}
.logo {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  background: none;
  padding: 0.2rem;
  font-weight: 700;
  font-size: 1.1rem;
  letter-spacing: -0.02em;
}
.logo-mark {
  display: block;
  filter: drop-shadow(0 2px 8px rgba(124, 108, 255, 0.45));
  transition: filter 0.2s ease;
}
.logo:hover .logo-mark {
  filter: drop-shadow(0 2px 14px rgba(124, 108, 255, 0.7));
}
.right {
  display: flex;
  align-items: center;
  gap: 0.45rem;
}
.add-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
}
.user {
  font-size: 0.75rem;
  max-width: 130px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
main {
  padding: 0.8rem;
}
</style>
