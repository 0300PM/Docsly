<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useUiStore } from '@/stores/ui'
import { activeElement, focusableIn, restoreFocus } from '@/lib/a11y'

const ui = useUiStore()
const overlay = ref<HTMLElement | null>(null)
let previous: HTMLElement | null = null
let media: MediaQueryList | null = null

const isDesktop = () => media?.matches ?? true

const onKeydown = (event: KeyboardEvent) => {
  if (event.key === 'Escape' && !isDesktop()) ui.sidebarOpen = false
}

const onViewportChange = () => {
  if (isDesktop()) ui.sidebarOpen = false
}

watch(
  () => ui.sidebarOpen,
  (open) => {
    if (!open) return
    previous = activeElement()
    requestAnimationFrame(() => {
      if (overlay.value) focusableIn(overlay.value)[0]?.focus()
    })
  },
)

onMounted(() => {
  media = matchMedia('(min-width: 1024px)')
  window.addEventListener('keydown', onKeydown)
  media.addEventListener('change', onViewportChange)
})

onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  media?.removeEventListener('change', onViewportChange)
  restoreFocus(previous)
})

const close = () => {
  ui.sidebarOpen = false
  restoreFocus(previous)
}
</script>

<template>
  <div class="flex min-h-dvh bg-[var(--app-bg)]">
    <div
      v-if="ui.sidebarOpen"
      ref="overlay"
      class="fixed inset-0 z-35 bg-black/60 backdrop-blur-sm lg:hidden"
      aria-hidden="true"
      @click="close"
    />
    <slot />
  </div>
</template>
