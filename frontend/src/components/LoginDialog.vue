<script setup lang="ts">
import { ref } from 'vue'
import { loginDialogOpen } from '../ui'
import { useAuth } from '../composables/useAuth'

const { login } = useAuth()
const email = ref('')
const password = ref('')
const busy = ref(false)
const err = ref('')

async function submit() {
  if (!email.value || !password.value) return
  busy.value = true
  err.value = ''
  try {
    await login(email.value, password.value)
    email.value = ''
    password.value = ''
    loginDialogOpen.value = false
  } catch (e) {
    err.value = (e as Error).message || '登录失败'
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <Teleport to="body">
    <div v-if="loginDialogOpen" class="overlay" @click.self="loginDialogOpen = false">
      <form class="dialog" @submit.prevent="submit">
        <h2>登录</h2>
        <p class="muted">账号由管理员发放；仅「存内容」需要登录，观看无需登录。</p>
        <input v-model="email" type="email" placeholder="邮箱" autocomplete="username" required />
        <input v-model="password" type="password" placeholder="密码" autocomplete="current-password" required />
        <p v-if="err" class="err">{{ err }}</p>
        <div class="actions">
          <button type="button" @click="loginDialogOpen = false">取消</button>
          <button type="submit" class="primary" :disabled="busy">
            {{ busy ? '登录中…' : '登录' }}
          </button>
        </div>
      </form>
    </div>
  </Teleport>
</template>

<style scoped>
.overlay {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.55);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 100;
  padding: 1rem;
}
.dialog {
  width: 100%;
  max-width: 360px;
  background: var(--panel);
  border-radius: var(--radius);
  padding: 1.2rem;
  display: flex;
  flex-direction: column;
  gap: 0.7rem;
}
h2 {
  margin: 0;
  font-size: 1.1rem;
}
p {
  margin: 0;
  font-size: 0.8rem;
}
.err {
  color: var(--danger);
}
.actions {
  display: flex;
  justify-content: flex-end;
  gap: 0.5rem;
}
</style>
