import { defineStore } from 'pinia'
import { computed, ref } from 'vue'

export interface Toast {
  id: string
  message: string
  tone: 'neutral' | 'success' | 'error'
}

export const useUiStore = defineStore('ui', () => {
  const commandOpen = ref(false)
  const paletteQuery = ref('')
  const sidebarOpen = ref(false)
  const toasts = ref<Toast[]>([])

  const notify = (message: string, tone: Toast['tone'] = 'neutral') => {
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`
    toasts.value = [...toasts.value, { id, message, tone }].slice(-4)
    setTimeout(() => {
      toasts.value = toasts.value.filter((toast) => toast.id !== id)
    }, 3600)
  }

  const dismiss = (id: string) => {
    toasts.value = toasts.value.filter((toast) => toast.id !== id)
  }

  const hasToasts = computed(() => toasts.value.length > 0)

  return {
    commandOpen,
    paletteQuery,
    sidebarOpen,
    toasts,
    hasToasts,
    notify,
    dismiss,
  }
})
