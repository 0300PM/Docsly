<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { NAV_ITEMS } from '@/router/navigation'
import { useSettingsStore } from '@/stores/settings'
import { useUiStore } from '@/stores/ui'
import { Moon, Menu, Search, Sun } from '@/components/ui/icon-registry'

const route = useRoute()
const ui = useUiStore()
const settings = useSettingsStore()

const current = computed(() => NAV_ITEMS.find((item) => item.name === route.name))
const isMac = navigator.platform.toUpperCase().includes('MAC')
const themeLabel = computed(() =>
  settings.resolvedTheme === 'dark' ? 'Włącz jasny motyw' : 'Włącz ciemny motyw',
)
</script>

<template>
  <header
    class="sticky top-0 z-30 flex h-12 shrink-0 items-center gap-3 border-b border-[var(--app-line)] bg-[var(--app-bg)]/85 px-3 backdrop-blur-md"
  >
    <button
      type="button"
      class="focus-ring grid h-8 w-8 place-items-center rounded-sm text-[var(--app-dim)] hover:text-[var(--app-ink)] lg:hidden"
      aria-label="Otwórz nawigację"
      aria-controls="app-sidebar"
      :aria-expanded="ui.sidebarOpen"
      @click="ui.sidebarOpen = true"
    >
      <Menu :size="16" aria-hidden="true" />
    </button>

    <div class="min-w-0 flex-1">
      <h1 class="truncate text-[13px] font-medium">{{ current?.label ?? 'Docsly' }}</h1>
      <p class="hidden truncate text-[11px] text-[var(--app-muted)] sm:block">
        {{ current?.description }}
      </p>
    </div>

    <button
      type="button"
      class="focus-ring hidden h-8 items-center gap-2 rounded-sm border border-[var(--app-line)] px-2 text-[11.5px] text-[var(--app-muted)] transition-colors hover:border-[var(--app-line-strong)] hover:text-[var(--app-dim)] sm:flex"
      aria-keyshortcuts="Control+K"
      @click="ui.openCommand()"
    >
      <Search :size="12" aria-hidden="true" />
      <span>Szukaj</span>
      <kbd class="mono rounded-xs border border-[var(--app-line-strong)] px-1 text-[10px]">
        {{ isMac ? '⌘' : 'Ctrl' }} K
      </kbd>
    </button>

    <button
      type="button"
      class="focus-ring grid h-8 w-8 place-items-center rounded-sm border border-[var(--app-line)] text-[var(--app-dim)] hover:text-[var(--app-ink)]"
      :aria-label="themeLabel"
      @click="settings.toggleTheme()"
    >
      <Sun v-if="settings.resolvedTheme === 'dark'" :size="13" aria-hidden="true" />
      <Moon v-else :size="13" aria-hidden="true" />
    </button>
  </header>
</template>
