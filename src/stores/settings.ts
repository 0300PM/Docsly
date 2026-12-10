import { defineStore } from 'pinia'
import { computed, ref, watch } from 'vue'
import type { Settings, ThemeMode } from '@/domain/models'

const STORAGE_KEY = 'docsly.settings'

const defaults = (): Settings => ({
  theme: 'dark',
  locale: 'pl',
  currency: 'PLN',
  viewMode: 'workspace',
  apiBaseUrl: 'http://localhost:8000',
  gatewayUrl: 'http://localhost:8080',
  reducedMotion: false,
})

const read = (): Settings => {
  if (typeof localStorage === 'undefined') return defaults()
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    return raw ? { ...defaults(), ...(JSON.parse(raw) as Partial<Settings>) } : defaults()
  } catch {
    return defaults()
  }
}

const systemPrefersDark = (): boolean =>
  typeof matchMedia === 'function' && matchMedia('(prefers-color-scheme: dark)').matches

export const useSettingsStore = defineStore('settings', () => {
  const settings = ref<Settings>(read())

  const resolvedTheme = computed<'dark' | 'light'>(() =>
    settings.value.theme === 'system' ? (systemPrefersDark() ? 'dark' : 'light') : settings.value.theme,
  )

  const applyTheme = () => {
    const root = document.documentElement
    root.classList.toggle('light', resolvedTheme.value === 'light')
    root.classList.toggle('dark', resolvedTheme.value === 'dark')
    root.classList.toggle('reduce-motion', settings.value.reducedMotion)
    root.style.colorScheme = resolvedTheme.value
    document
      .querySelector('meta[name="theme-color"]')
      ?.setAttribute('content', resolvedTheme.value === 'dark' ? '#0a0a0a' : '#fafafa')
  }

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
      localStorage.setItem(STORAGE_KEY, JSON.stringify(value))
      applyTheme()
    },
    { deep: true },
  )

  if (typeof matchMedia === 'function') {
    matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => {
      if (settings.value.theme === 'system') applyTheme()
    })
  }

  applyTheme()

  return { settings, resolvedTheme, setTheme, toggleTheme, patch, applyTheme }
})
