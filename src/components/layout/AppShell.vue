<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { NAV_ITEMS } from '@/router/navigation'
import { useUiStore } from '@/stores/ui'
import { useWorkspaceStore } from '@/stores/workspace'

const ui = useUiStore()
const workspace = useWorkspaceStore()
const router = useRouter()
const route = useRoute()

let sequence = ''
let lastKeyAt = 0
let listener: AbortController | null = null

const onKeydown = (event: KeyboardEvent) => {
  const target = event.target as HTMLElement | null
  const typing = target?.closest('input, textarea, select, [contenteditable="true"]')

  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
    event.preventDefault()
    ui.commandOpen = !ui.commandOpen
    return
  }

  if (typing || event.metaKey || event.ctrlKey || event.altKey) return

  const key = event.key.toLowerCase()

  if (key === 'g') {
    sequence = 'g'
    lastKeyAt = Date.now()
    return
  }

  if (sequence === 'g' && Date.now() - lastKeyAt < 900) {
    sequence = ''
    const item = NAV_ITEMS.find((entry) => entry.shortcut === `g ${key}`)
    if (item) {
      event.preventDefault()
      router.push(item.path)
    }
    return
  }

  sequence = ''

  if (route.name === 'dashboard' && key === 'n') {
    event.preventDefault()
    workspace.createNote()
    router.push('/notatki')
  }
}

const sidebarVisible = computed(() => ui.sidebarOpen)

onMounted(() => {
  listener = new AbortController()
  window.addEventListener('keydown', onKeydown, { signal: listener.signal })
  void workspace.hydrate()
})

onBeforeUnmount(() => {
  listener?.abort()
})
</script>

<template>
  <div class="flex min-h-dvh bg-[var(--app-bg)]">
    <div
      v-if="sidebarVisible"
      class="fixed inset-0 z-35 bg-black/60 backdrop-blur-sm lg:hidden"
      aria-hidden="true"
      @click="ui.sidebarOpen = false"
    />
    <slot />
  </div>
</template>
