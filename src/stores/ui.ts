import { defineStore } from 'pinia'
import { ref } from 'vue'

export type ToastTone = 'neutral' | 'success' | 'error'

export interface Toast {
  id: string
  message: string
  tone: ToastTone
}

const RAIL_KEY = 'docsly.sidebar.rail'

const MAX_TOASTS = 4
const TOAST_LIFETIME = 5000

export const useUiStore = defineStore('ui', () => {
  const commandOpen = ref(false)
  const paletteQuery = ref('')
  const sidebarOpen = ref(false)
  const sidebarRail = ref(localStorage.getItem(RAIL_KEY) === '1')
  const toasts = ref<Toast[]>([])
  const timers = new Map<string, ReturnType<typeof setTimeout>>()

  const dismiss = (id: string) => {
    const timer = timers.get(id)
    if (timer) clearTimeout(timer)
    timers.delete(id)
    toasts.value = toasts.value.filter((toast) => toast.id !== id)
  }

  const notify = (message: string, tone: ToastTone = 'neutral') => {
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`
    const next = [...toasts.value, { id, message, tone }]
    for (const stale of next.slice(0, Math.max(0, next.length - MAX_TOASTS))) dismiss(stale.id)
    toasts.value = next.slice(-MAX_TOASTS)
    timers.set(
      id,
      setTimeout(() => dismiss(id), TOAST_LIFETIME),
    )
  }

  const toggleSidebarRail = () => {
    sidebarRail.value = !sidebarRail.value
    localStorage.setItem(RAIL_KEY, sidebarRail.value ? '1' : '0')
  }

  const openCommand = () => {
    commandOpen.value = true
  }

  const closeCommand = () => {
    commandOpen.value = false
    paletteQuery.value = ''
  }

  const toggleCommand = () => {
    if (commandOpen.value) closeCommand()
    else openCommand()
  }

  return {
    commandOpen,
    paletteQuery,
    sidebarOpen,
    sidebarRail,
    toasts,
    notify,
    dismiss,
    toggleSidebarRail,
    openCommand,
    closeCommand,
    toggleCommand,
  }
})
