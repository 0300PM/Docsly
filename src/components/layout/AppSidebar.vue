<script setup lang="ts">
import { useRoute } from 'vue-router'
import { NAV_GROUPS, NAV_ITEMS } from '@/router/navigation'
import { useUiStore } from '@/stores/ui'
import { useWorkspaceStore } from '@/stores/workspace'
import { Close } from '@/components/ui/icon-registry'

const route = useRoute()
const ui = useUiStore()
const workspace = useWorkspaceStore()

const counts: Record<string, number> = {}
const itemsFor = (group: string) => NAV_ITEMS.filter((item) => item.group === group)
</script>

<template>
  <aside
    class="fixed inset-y-0 left-0 z-40 flex w-[236px] shrink-0 flex-col border-r border-[var(--app-line)] bg-[var(--app-bg)] transition-transform duration-200 lg:static lg:translate-x-0"
    :class="ui.sidebarOpen ? 'translate-x-0' : '-translate-x-full'"
    aria-label="Nawigacja główna"
  >
    <div class="flex h-12 items-center justify-between border-b border-[var(--app-line)] px-3">
      <RouterLink to="/" class="focus-ring flex items-center gap-2 rounded-sm" @click="ui.sidebarOpen = false">
        <span class="grid h-6 w-6 place-items-center rounded-sm bg-[var(--color-accent)] text-[13px] font-bold text-[#0a0a0a]">
          D
        </span>
        <span class="text-[13px] font-semibold tracking-tight">Docsly</span>
      </RouterLink>
      <button
        type="button"
        class="focus-ring grid h-6 w-6 place-items-center rounded-sm text-[var(--app-muted)] lg:hidden"
        aria-label="Zamknij nawigację"
        @click="ui.sidebarOpen = false"
      >
        <Close :size="14" />
      </button>
    </div>

    <nav class="flex-1 overflow-y-auto px-2 py-3">
      <div v-for="group in NAV_GROUPS" :key="group" class="mb-4">
        <p class="px-2 pb-1.5 text-[10px] tracking-[0.12em] text-[var(--app-muted)] uppercase">{{ group }}</p>
        <ul class="space-y-px">
          <li v-for="item in itemsFor(group)" :key="item.name">
            <RouterLink
              :to="item.path"
              class="focus-ring group flex items-center gap-2 rounded-sm px-2 py-[6px] text-[12.5px] transition-colors"
              :class="
                route.name === item.name
                  ? 'bg-[var(--app-raised)] text-[var(--app-ink)]'
                  : 'text-[var(--app-dim)] hover:bg-[var(--app-raised)] hover:text-[var(--app-ink)]'
              "
              @click="ui.sidebarOpen = false"
            >
              <component
                :is="item.icon"
                :size="14"
                :class="route.name === item.name ? 'text-[var(--color-accent)]' : 'text-[var(--app-muted)]'"
              />
              <span class="flex-1 truncate">{{ item.label }}</span>
              <span v-if="counts[item.name]" class="mono text-[10px] text-[var(--app-muted)]">{{ counts[item.name] }}</span>
              <span
                v-else-if="route.name === item.name"
                class="h-1 w-1 rounded-full bg-[var(--color-accent)]"
                aria-hidden="true"
              />
            </RouterLink>
          </li>
        </ul>
      </div>
    </nav>

    <div class="border-t border-[var(--app-line)] px-3 py-2.5">
      <RouterLink to="/ustawienia" class="focus-ring flex items-center gap-2 rounded-sm py-1 text-[11.5px] text-[var(--app-dim)] hover:text-[var(--app-ink)]">
        <span class="h-1.5 w-1.5 rounded-full" :class="workspace.repository.mode === 'api' ? 'bg-[var(--color-accent)]' : 'bg-[var(--app-muted)]'" />
        <span class="truncate">{{ workspace.workspace.name }}</span>
      </RouterLink>
      <p class="mono truncate text-[10px] text-[var(--app-muted)]">
        {{ workspace.repository.mode === 'api' ? 'API · Django' : 'lokalnie · localStorage' }}
      </p>
    </div>
  </aside>
</template>
