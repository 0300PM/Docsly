<script setup lang="ts">
import { Close } from './icon-registry'

withDefaults(defineProps<{ count: number; label?: string }>(), { label: 'zaznaczonych' })

const emit = defineEmits<{ clear: [] }>()
</script>

<template>
  <div
    v-if="count"
    class="sticky bottom-3 z-20 flex flex-wrap items-center gap-2 rounded-md border border-[var(--app-line-strong)] bg-[var(--app-raised)] px-2.5 py-2 shadow-lg"
    role="region"
    aria-label="Akcje na zaznaczonych"
  >
    <span class="mono text-[11.5px] text-[var(--app-ink)]">{{ count }} {{ label }}</span>
    <div class="ml-auto flex flex-wrap items-center gap-1.5">
      <slot />
      <button
        type="button"
        class="focus-ring grid h-7 w-7 place-items-center rounded-sm text-[var(--app-muted)] hover:text-[var(--app-ink)]"
        aria-label="Odznacz wszystko"
        @click="emit('clear')"
      >
        <Close :size="12" aria-hidden="true" />
      </button>
    </div>
  </div>
</template>
