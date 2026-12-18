<script setup lang="ts">
import { onBeforeUnmount, onMounted, watch } from 'vue'
import { Close } from './icon-registry'

const props = withDefaults(
  defineProps<{ open: boolean; title: string; description?: string; width?: string }>(),
  { description: '', width: 'min(420px, 100vw)' },
)
const emit = defineEmits<{ close: [] }>()

const onKeydown = (event: KeyboardEvent) => {
  if (event.key === 'Escape' && props.open) emit('close')
}

watch(
  () => props.open,
  (open) => {
    document.body.style.overflow = open ? 'hidden' : ''
  },
)

onMounted(() => window.addEventListener('keydown', onKeydown))
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKeydown)
  document.body.style.overflow = ''
})
</script>

<template>
  <Transition
    enter-active-class="transition-opacity duration-150"
    leave-active-class="transition-opacity duration-150"
    enter-from-class="opacity-0"
    leave-to-class="opacity-0"
  >
    <div
      v-if="open"
      class="fixed inset-0 z-45 flex justify-end bg-black/50"
      @click.self="emit('close')"
    >
      <section
        class="flex h-full flex-col border-l border-[var(--app-line-strong)] bg-[var(--app-bg)] shadow-2xl"
        :style="{ width }"
        role="dialog"
        aria-modal="true"
        :aria-label="title"
      >
        <header
          class="flex items-start justify-between gap-3 border-b border-[var(--app-line)] px-4 py-3"
        >
          <div class="min-w-0">
            <h2 class="truncate text-[14px] font-semibold tracking-tight">{{ title }}</h2>
            <p v-if="description" class="mt-0.5 text-[11.5px] text-[var(--app-muted)]">
              {{ description }}
            </p>
          </div>
          <button
            type="button"
            class="focus-ring grid h-7 w-7 shrink-0 place-items-center rounded-sm text-[var(--app-muted)] hover:text-[var(--app-ink)]"
            aria-label="Zamknij panel"
            @click="emit('close')"
          >
            <Close :size="14" aria-hidden="true" />
          </button>
        </header>
        <div class="min-h-0 flex-1 overflow-y-auto px-4 py-3">
          <slot />
        </div>
        <footer
          v-if="$slots.footer"
          class="flex items-center justify-end gap-2 border-t border-[var(--app-line)] px-4 py-2.5"
        >
          <slot name="footer" />
        </footer>
      </section>
    </div>
  </Transition>
</template>
