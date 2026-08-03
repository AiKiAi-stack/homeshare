<script setup lang="ts">
import { useRouter } from 'vue-router'
import { useAuth } from './composables/useAuth'
import { loginDialogOpen } from './ui'
import LoginDialog from './components/LoginDialog.vue'
import ToastHost from './components/ToastHost.vue'

const router = useRouter()
const { isLoggedIn, currentUser, logout } = useAuth()
</script>

<template>
  <header class="topbar">
    <button class="logo" @click="router.push('/')">
      <svg
        class="logo-mark"
        viewBox="0 0 24 24"
        width="22"
        height="22"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
        stroke-linejoin="round"
        aria-hidden="true"
      >
        <rect x="3" y="3" width="18" height="18" rx="5" />
        <path d="M10 8.6 15 12l-5 3.4z" fill="currentColor" stroke="none" />
      </svg>
      <span>homeshare</span>
    </button>
    <div class="right">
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
  padding: 0.7rem 0.9rem;
  background: rgba(15, 17, 21, 0.88);
  backdrop-filter: blur(8px);
  border-bottom: 1px solid #1d212a;
}
.logo {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  background: none;
  padding: 0.2rem;
  font-weight: 700;
  font-size: 1.02rem;
  letter-spacing: -0.01em;
}
.logo-mark {
  color: var(--accent-2);
  display: block;
}
.logo:hover .logo-mark {
  color: var(--accent);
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
