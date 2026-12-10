<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'
import { Close } from './icon-registry'

const props = withDefaults(
  defineProps<{ open: boolean; title: string; description?: string; width?: string }>(),
  { description: '', width: '480px' },
)
const emit = defineEmits<{ close: [] }>()
const panel = ref<HTMLElement | null>(null)

watch(
  () => props.open,
  async (open) => {
    if (!open) return
    await nextTick()
    panel.value?.querySelector<HTMLElement>('input, textarea, select, button')?.focus()
  },
)

const onKeydown = (event: KeyboardEvent) => {
  if (event.key === 'Escape') emit('close')
}
</script>

<template>
  <Teleport to="body">
    <Transition name="fade">
      <div
        v-if="open"
        class="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-black/60 p-4 pt-[10vh] backdrop-blur-sm"
        role="dialog"
        aria-modal="true"
        :aria-label="title"
        @click.self="emit('close')"
        @keydown="onKeydown"
      >
        <div
          ref="panel"
          class="w-full rounded-md border border-[var(--app-line-strong)] bg-[var(--app-surface)] shadow-[0_24px_80px_-24px_rgba(0,0,0,0.8)]"
          :style="{ maxWidth: width }"
        >
          <header class="flex items-start justify-between gap-4 border-b border-[var(--app-line)] px-4 py-3">
            <div>
              <h2 class="text-[13px] font-semibold">{{ title }}</h2>
              <p v-if="description" class="mt-0.5 text-[11.5px] text-[var(--app-muted)]">{{ description }}</p>
            </div>
            <button
              type="button"
              class="focus-ring -mr-1 grid h-6 w-6 place-items-center rounded-sm text-[var(--app-muted)] hover:text-[var(--app-ink)]"
              aria-label="Zamknij"
              @click="emit('close')"
            >
              <Close :size="14" />
            </button>
          </header>
          <div class="px-4 py-4">
            <slot />
          </div>
          <footer v-if="$slots.footer" class="flex justify-end gap-2 border-t border-[var(--app-line)] px-4 py-3">
            <slot name="footer" />
          </footer>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.14s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
