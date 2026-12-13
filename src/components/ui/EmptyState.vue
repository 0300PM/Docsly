<script setup lang="ts">
import type { Component } from 'vue'

withDefaults(
  defineProps<{ title: string; description?: string; icon?: Component; actionLabel?: string }>(),
  { description: '', actionLabel: '', icon: undefined },
)
const emit = defineEmits<{ action: [] }>()
</script>

<template>
  <div class="flex flex-col items-center justify-center gap-3 px-6 py-14 text-center">
    <div
      v-if="icon"
      class="grid h-10 w-10 place-items-center rounded-md border border-[var(--app-line)] bg-[var(--app-raised)] text-[var(--app-muted)]"
    >
      <component :is="icon" :size="18" />
    </div>
    <div>
      <p class="text-[13px] font-medium text-[var(--app-ink)]">{{ title }}</p>
      <p v-if="description" class="mx-auto mt-1 max-w-sm text-[12px] text-[var(--app-muted)]">
        {{ description }}
      </p>
    </div>
    <button
      v-if="actionLabel"
      type="button"
      class="focus-ring rounded-sm border border-[var(--app-line-strong)] px-3 py-1.5 text-[12px] text-[var(--app-ink)] hover:border-[var(--color-accent)] hover:text-[var(--color-accent)]"
      @click="emit('action')"
    >
      {{ actionLabel }}
    </button>
    <slot />
  </div>
</template>
