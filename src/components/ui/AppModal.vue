<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'
import { activeElement, restoreFocus, trapTab } from '@/lib/a11y'
import { Close } from './icon-registry'

const props = withDefaults(
  defineProps<{ open: boolean; title: string; description?: string; width?: string }>(),
  { description: '', width: '480px' },
)
const emit = defineEmits<{ close: [] }>()

const dialog = ref<HTMLElement | null>(null)
let previous: HTMLElement | null = null

const close = () => emit('close')

watch(
  () => props.open,
  async (open) => {
    if (!open) {
      restoreFocus(previous)
      return
    }
    previous = activeElement()
    await nextTick()
    if (!dialog.value) return
    const target = dialog.value.querySelector<HTMLElement>(
      '[data-autofocus], input, textarea, select, button',
    )
    target?.focus()
  },
)

const onKeydown = (event: KeyboardEvent) => {
  if (event.key === 'Escape') {
    event.stopPropagation()
    close()
    return
  }
  trapTab(event, dialog.value)
}
</script>

<template>
  <Teleport to="body">
    <Transition name="fade">
      <div
        v-if="open"
        class="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-black/60 p-4 pt-[10vh] backdrop-blur-sm"
        @click.self="close"
        @keydown="onKeydown"
      >
        <div
          ref="dialog"
          class="w-full rounded-md border border-[var(--app-line-strong)] bg-[var(--app-surface)] shadow-[0_24px_80px_-24px_rgba(0,0,0,0.8)]"
          role="dialog"
          aria-modal="true"
          aria-labelledby="modal-title"
          :aria-describedby="description ? 'modal-description' : undefined"
          :style="{ maxWidth: width }"
        >
          <header
            class="flex items-start justify-between gap-4 border-b border-[var(--app-line)] px-4 py-3"
          >
            <div>
              <h2 id="modal-title" class="text-[13px] font-semibold">{{ title }}</h2>
              <p
                v-if="description"
                id="modal-description"
                class="mt-0.5 text-[11.5px] text-[var(--app-muted)]"
              >
                {{ description }}
              </p>
            </div>
            <button
              type="button"
              class="focus-ring -mr-1 grid h-7 w-7 place-items-center rounded-sm text-[var(--app-muted)] hover:text-[var(--app-ink)]"
              aria-label="Zamknij"
              @click="close"
            >
              <Close :size="14" aria-hidden="true" />
            </button>
          </header>
          <div class="px-4 py-4">
            <slot />
          </div>
          <footer
            v-if="$slots.footer"
            class="flex justify-end gap-2 border-t border-[var(--app-line)] px-4 py-3"
          >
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

@media (prefers-reduced-motion: reduce) {
  .fade-enter-active,
  .fade-leave-active {
    transition: none;
  }
}
</style>
