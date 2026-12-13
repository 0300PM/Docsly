<script setup lang="ts">
import { onBeforeUnmount, onMounted } from 'vue'
import { RouterView } from 'vue-router'
import AppShell from '@/components/layout/AppShell.vue'
import AppHeader from '@/components/layout/AppHeader.vue'
import AppSidebar from '@/components/layout/AppSidebar.vue'
import CommandPalette from '@/components/ui/CommandPalette.vue'
import ToastStack from '@/components/ui/ToastStack.vue'
import { useGlobalShortcuts } from '@/composables/useGlobalShortcuts'
import { useWorkspaceStore } from '@/stores/workspace'

const workspace = useWorkspaceStore()
const shortcuts = useGlobalShortcuts()

onMounted(() => {
  shortcuts.bind()
  void workspace.hydrate()
})

onBeforeUnmount(() => shortcuts.unbind())
</script>

<template>
  <AppShell>
    <a href="#main" class="skip-link">Przejdź do treści</a>
    <AppSidebar />
    <div class="flex min-w-0 flex-1 flex-col">
      <AppHeader />
      <main id="main" tabindex="-1" class="min-h-0 flex-1 focus:outline-none">
        <RouterView v-slot="{ Component }">
          <component :is="Component" />
        </RouterView>
      </main>
    </div>
    <CommandPalette />
    <ToastStack />
  </AppShell>
</template>
