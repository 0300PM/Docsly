import { defineStore } from 'pinia'
import { computed, ref, watch } from 'vue'
import { API_URL } from '@/domain/collections'
import type { Settings, ThemeMode } from '@/domain/models'
import { readStored, writeStored } from '@/lib/storage'

const STORAGE_KEY = 'docsly.settings'

const defaults = (): Settings => ({
  theme: 'dark',
  locale: 'pl',
  currency: 'PLN',
  viewMode: 'workspace',
  apiBaseUrl: API_URL,
  gatewayUrl: API_URL,
  reducedMotion: false,
})

const darkQuery = (): MediaQueryList | null =>
  typeof matchMedia === 'function' ? matchMedia('(prefers-color-scheme: dark)') : null

const systemPrefersDark = (): boolean => darkQuery()?.matches ?? false

const applyDocumentTheme = (theme: 'dark' | 'light', reducedMotion: boolean): void => {
  const root = document.documentElement
  root.classList.toggle('light', theme === 'light')
  root.classList.toggle('dark', theme === 'dark')
  root.classList.toggle('reduce-motion', reducedMotion)
  root.style.colorScheme = theme
  document
    .querySelector('meta[name="theme-color"]')
    ?.setAttribute('content', theme === 'dark' ? '#0a0a0a' : '#fafafa')
}

export const useSettingsStore = defineStore('settings', () => {
  const settings = ref<Settings>({
    ...defaults(),
    ...readStored<Partial<Settings>>(STORAGE_KEY, {}),
  })
  const prefersDark = ref(systemPrefersDark())

  const resolvedTheme = computed<'dark' | 'light'>(() => {
    if (settings.value.theme !== 'system') return settings.value.theme
    return prefersDark.value ? 'dark' : 'light'
  })

  const applyTheme = () => applyDocumentTheme(resolvedTheme.value, settings.value.reducedMotion)

  const setTheme = (theme: ThemeMode) => {
    settings.value = { ...settings.value, theme }
  }

  const patch = (partial: Partial<Settings>) => {
    settings.value = { ...settings.value, ...partial }
  }

  const toggleTheme = () => {
    setTheme(resolvedTheme.value === 'dark' ? 'light' : 'dark')
  }

  watch(
    settings,
    (value) => {
      writeStored(STORAGE_KEY, value)
      applyTheme()
    },
    { deep: true, flush: 'sync' },
  )

  darkQuery()?.addEventListener('change', (event) => {
    prefersDark.value = event.matches
    if (settings.value.theme === 'system') applyTheme()
  })

  applyTheme()

  return { settings, resolvedTheme, setTheme, toggleTheme, patch, applyTheme }
})
