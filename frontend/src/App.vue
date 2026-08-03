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
      <span class="logo-mark">⬡</span>
      <span>homeshare</span>
    </button>
    <div class="right">
      <button class="primary" @click="router.push('/add')">＋ 存链接</button>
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
  gap: 0.4rem;
  background: none;
  padding: 0;
  font-weight: 700;
  font-size: 1.02rem;
}
.logo-mark {
  color: var(--accent-2);
  font-size: 1.25rem;
}
.right {
  display: flex;
  align-items: center;
  gap: 0.45rem;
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
