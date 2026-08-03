import { reactive } from 'vue'

export interface ToastItem {
  id: number
  message: string
  type: 'info' | 'success' | 'error'
}

export const toasts = reactive<ToastItem[]>([])
let nextId = 1

export function toast(message: string, type: ToastItem['type'] = 'info', duration = 3000): void {
  const id = nextId++
  toasts.push({ id, message, type })
  setTimeout(() => {
    const idx = toasts.findIndex((t) => t.id === id)
    if (idx >= 0) toasts.splice(idx, 1)
  }, duration)
}
