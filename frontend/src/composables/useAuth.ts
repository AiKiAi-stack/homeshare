import { computed, ref } from 'vue'
import { pb } from '../lib/pb'
import type { UserRef } from '../types'

const currentUser = ref<UserRef | null>(
  (pb.authStore.model as UserRef | null) ?? null,
)

pb.authStore.onChange(() => {
  currentUser.value = (pb.authStore.model as UserRef | null) ?? null
})

export function useAuth() {
  const isLoggedIn = computed(() => !!currentUser.value)

  async function login(email: string, password: string): Promise<void> {
    await pb.collection('users').authWithPassword(email, password)
  }

  function logout(): void {
    pb.authStore.clear()
  }

  return { isLoggedIn, currentUser, login, logout }
}
