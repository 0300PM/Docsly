<script setup lang="ts">
import { useRoute } from 'vue-router'
import { NAV_GROUPS, NAV_ITEMS } from '@/router/navigation'
import { useUiStore } from '@/stores/ui'
import { useWorkspaceStore } from '@/stores/workspace'
import { useWorkspaceHealth } from '@/composables/useWorkspaceHealth'
import { Close, PanelLeft, Settings } from '@/components/ui/icon-registry'
import SidebarGroup from './SidebarGroup.vue'
import SidebarLink from './SidebarLink.vue'

const route = useRoute()
const ui = useUiStore()
const workspace = useWorkspaceStore()
const health = useWorkspaceHealth()

const itemsFor = (group: string) => NAV_ITEMS.filter((item) => item.group === group)

const close = () => {
  ui.sidebarOpen = false
}
</script>

<template>
  <aside
    id="app-sidebar"
    class="fixed inset-y-0 left-0 z-40 flex shrink-0 flex-col border-r border-[var(--app-line)] bg-[var(--app-bg)] transition-[transform,width] duration-200 motion-reduce:transition-none lg:static lg:translate-x-0"
    :class="[
      ui.sidebarRail ? 'w-[252px] lg:w-[56px]' : 'w-[252px]',
      ui.sidebarOpen ? 'translate-x-0' : '-translate-x-full',
    ]"
    :inert="ui.sidebarOpen ? false : undefined"
    aria-label="Nawigacja główna"
  >
    <div
      class="flex h-12 items-center justify-between gap-1 border-b border-[var(--app-line)] px-2"
    >
      <RouterLink
        to="/"
        class="focus-ring flex items-center gap-2 rounded-sm"
        @click="ui.sidebarOpen = false"
      >
        <span
          class="grid h-6 w-6 shrink-0 place-items-center rounded-sm bg-[var(--color-accent)] text-[13px] font-bold text-[#0a0a0a]"
          aria-hidden="true"
        >
          D
        </span>
        <span class="flex flex-col leading-none" :class="ui.sidebarRail ? 'lg:hidden' : ''">
          <span class="text-[13px] font-semibold tracking-tight">Docsly</span>
          <span class="mono text-[10px] text-[var(--app-muted)]">workspace</span>
        </span>
      </RouterLink>
      <button
        type="button"
        class="focus-ring hidden h-7 w-7 shrink-0 place-items-center rounded-sm text-[var(--app-muted)] hover:text-[var(--app-ink)] lg:grid"
        :aria-label="ui.sidebarRail ? 'Rozwiń nawigację' : 'Zwiń nawigację'"
        :aria-pressed="ui.sidebarRail"
        @click="ui.toggleSidebarRail()"
      >
        <PanelLeft :size="14" aria-hidden="true" />
      </button>
      <button
        type="button"
        class="focus-ring grid h-7 w-7 place-items-center rounded-sm text-[var(--app-muted)] hover:text-[var(--app-ink)] lg:hidden"
        aria-label="Zamknij nawigację"
        @click="close"
      >
        <Close :size="14" />
      </button>
    </div>

    <nav
      class="flex-1 overflow-y-auto px-2 py-2.5"
      :class="ui.sidebarRail ? 'lg:px-1' : ''"
      aria-label="Moduły"
    >
      <template v-if="ui.sidebarRail">
        <div class="hidden lg:block">
          <ul class="space-y-0.5">
            <li v-for="item in NAV_ITEMS" :key="item.name">
              <RouterLink
                :to="item.path"
                class="focus-ring grid h-8 w-8 place-items-center rounded-sm"
                :class="
                  route.name === item.name
                    ? 'bg-[var(--app-raised)] text-[var(--color-accent)]'
                    : 'text-[var(--app-muted)] hover:bg-[var(--app-raised)] hover:text-[var(--app-ink)]'
                "
                :title="item.label"
                :aria-label="item.label"
                :aria-current="route.name === item.name ? 'page' : undefined"
              >
                <component :is="item.icon" :size="15" aria-hidden="true" />
              </RouterLink>
            </li>
          </ul>
        </div>
        <div class="lg:hidden">
          <div v-for="group in NAV_GROUPS" :key="group">
            <SidebarGroup :title="group" :items="itemsFor(group)" />
          </div>
        </div>
      </template>
      <div v-else>
        <div v-for="group in NAV_GROUPS" :key="group">
          <SidebarGroup :title="group" :items="itemsFor(group)" />
        </div>
      </div>
      <div class="mt-1 border-t border-[var(--app-line)] pt-1.5">
        <div :class="ui.sidebarRail ? 'lg:hidden' : ''">
          <SidebarLink name="settings" path="/ustawienia" label="Ustawienia" :icon="Settings" />
        </div>
        <RouterLink
          v-if="ui.sidebarRail"
          to="/ustawienia"
          class="focus-ring hidden h-8 w-8 place-items-center rounded-sm text-[var(--app-muted)] hover:bg-[var(--app-raised)] hover:text-[var(--app-ink)] lg:grid"
          title="Ustawienia"
          aria-label="Ustawienia"
        >
          <Settings :size="15" aria-hidden="true" />
        </RouterLink>
      </div>
    </nav>

    <div
      class="border-t border-[var(--app-line)] px-3 py-2.5"
      :class="ui.sidebarRail ? 'lg:hidden' : ''"
    >
      <p class="mono text-[10px] tracking-[0.1em] text-[var(--app-muted)] uppercase">
        Stan przestrzeni
      </p>
      <dl class="mt-1.5 space-y-1">
        <div v-for="item in health.items.value" :key="item.id" class="flex items-center gap-1.5">
          <span
            class="h-1.5 w-1.5 shrink-0 rounded-full"
            :class="{
              'bg-[var(--color-accent)]': item.tone === 'ok',
              'bg-[var(--color-warn)]': item.tone === 'warn',
              'bg-[var(--color-danger)]': item.tone === 'down',
            }"
            aria-hidden="true"
          />
          <dt class="sr-only">{{ item.label }}</dt>
          <dd class="mono truncate text-[11px] text-[var(--app-dim)]">
            <span class="text-[var(--app-muted)]">{{ item.label }}:</span> {{ item.value }}
          </dd>
        </div>
      </dl>
      <p
        v-if="workspace.lastSyncError"
        class="mt-1.5 truncate text-[11px] text-[var(--color-danger)]"
      >
        {{ workspace.lastSyncError }}
      </p>
    </div>
  </aside>
</template>
