<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { NAV_ITEMS } from '@/router/navigation'
import { useSettingsStore } from '@/stores/settings'
import { useUiStore } from '@/stores/ui'
import { useWorkspaceStore } from '@/stores/workspace'
import { Moon, Menu, Search, Sun } from '@/components/ui/icon-registry'

const route = useRoute()
const ui = useUiStore()
const settings = useSettingsStore()
const workspace = useWorkspaceStore()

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

    <div class="flex min-w-0 flex-1 items-center gap-2">
      <span
        class="hidden shrink-0 items-center gap-1.5 rounded-sm border border-[var(--app-line)] px-1.5 py-0.5 text-[11px] text-[var(--app-dim)] md:inline-flex"
      >
        <span
          class="h-1.5 w-1.5 rounded-full"
          :class="
            workspace.repository.mode === 'api'
              ? 'bg-[var(--color-accent)]'
              : 'bg-[var(--app-muted)]'
          "
          aria-hidden="true"
        />
        {{ workspace.workspace.name }}
      </span>
      <span class="hidden text-[var(--app-muted)] md:inline" aria-hidden="true">/</span>
      <div class="min-w-0">
        <h1 class="truncate text-[13px] font-medium">{{ current?.label ?? 'Docsly' }}</h1>
        <p class="hidden truncate text-[11px] text-[var(--app-muted)] sm:block">
          {{ current?.description }}
        </p>
      </div>
    </div>

    <span
      v-if="workspace.pendingCount"
      class="mono hidden shrink-0 rounded-sm border border-[var(--app-line-strong)] px-1.5 text-[10.5px] text-[var(--color-warn)] sm:inline"
      :title="`${workspace.pendingCount} zmian w kolejce zapisu`"
    >
      zapis · {{ workspace.pendingCount }}
    </span>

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
