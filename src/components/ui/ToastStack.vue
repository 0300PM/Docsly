<script setup lang="ts">
import { useUiStore } from '@/stores/ui'
import { Close } from './icon-registry'

const ui = useUiStore()
</script>

<template>
  <Teleport to="body">
    <div
      class="pointer-events-none fixed right-4 bottom-4 z-60 flex w-[min(320px,calc(100vw-2rem))] flex-col gap-2"
      role="status"
      aria-live="polite"
      aria-atomic="false"
    >
      <TransitionGroup name="toast">
        <div
          v-for="toast in ui.toasts"
          :key="toast.id"
          class="pointer-events-auto flex items-start gap-2 rounded-sm border bg-[var(--app-raised)] px-3 py-2 text-[12.5px] shadow-[0_12px_40px_-16px_rgba(0,0,0,0.9)]"
          :class="{
            'border-[var(--app-line-strong)] text-[var(--app-ink)]': toast.tone === 'neutral',
            'border-[#a8ff0055] text-[var(--color-accent)]': toast.tone === 'success',
            'border-[#ff5f5655] text-[var(--color-danger)]': toast.tone === 'error',
          }"
        >
          <p class="flex-1">
            <span class="sr-only">{{ toast.tone === 'error' ? 'Błąd: ' : '' }}</span>
            {{ toast.message }}
          </p>
          <button
            type="button"
            class="focus-ring grid h-6 w-6 shrink-0 place-items-center rounded-sm text-[var(--app-muted)] hover:text-[var(--app-ink)]"
            aria-label="Zamknij powiadomienie"
            @click="ui.dismiss(toast.id)"
          >
            <Close :size="12" aria-hidden="true" />
          </button>
        </div>
      </TransitionGroup>
    </div>
  </Teleport>
</template>

<style scoped>
.toast-enter-active,
.toast-leave-active {
  transition:
    opacity 0.18s ease,
    transform 0.18s ease;
}
.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translateY(6px);
}

@media (prefers-reduced-motion: reduce) {
  .toast-enter-active,
  .toast-leave-active {
    transition: none;
  }
}
</style>
