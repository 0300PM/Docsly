<script setup lang="ts">
import { RouterView } from 'vue-router'
import AppShell from '@/components/layout/AppShell.vue'
import AppHeader from '@/components/layout/AppHeader.vue'
import AppSidebar from '@/components/layout/AppSidebar.vue'
import CommandPalette from '@/components/ui/CommandPalette.vue'
import ToastStack from '@/components/ui/ToastStack.vue'
</script>

<template>
  <AppShell>
    <a
      href="#main"
      class="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-80 focus:rounded-sm focus:bg-[var(--color-accent)] focus:px-3 focus:py-1.5 focus:text-[12px] focus:text-[#0a0a0a]"
    >
      Przejdź do treści
    </a>
    <AppSidebar />
    <div class="flex min-w-0 flex-1 flex-col">
      <AppHeader />
      <main id="main" class="min-h-0 flex-1">
        <RouterView v-slot="{ Component }">
          <component :is="Component" />
        </RouterView>
      </main>
    </div>
    <CommandPalette />
    <ToastStack />
  </AppShell>
</template>
