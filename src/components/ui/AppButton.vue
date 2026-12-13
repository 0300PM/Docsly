<script setup lang="ts">
import type { Component } from 'vue'

withDefaults(
  defineProps<{
    variant?: 'primary' | 'secondary' | 'ghost' | 'danger'
    size?: 'sm' | 'md'
    icon?: Component
    type?: 'button' | 'submit'
    disabled?: boolean
    block?: boolean
  }>(),
  {
    variant: 'secondary',
    size: 'md',
    type: 'button',
    disabled: false,
    block: false,
    icon: undefined,
  },
)
</script>

<template>
  <button
    :type="type"
    :disabled="disabled"
    class="focus-ring inline-flex items-center justify-center gap-1.5 rounded-sm border font-medium transition-colors duration-150 disabled:cursor-not-allowed disabled:opacity-45"
    :class="[
      size === 'sm' ? 'h-7 px-2.5 text-[12px]' : 'h-8 px-3 text-[13px]',
      block ? 'w-full' : '',
      {
        'border-[var(--color-accent)] bg-[var(--color-accent)] text-[#0a0a0a] hover:bg-[#c2ff3d]':
          variant === 'primary',
        'border-[var(--app-line-strong)] bg-[var(--app-raised)] text-[var(--app-ink)] hover:border-[var(--app-muted)]':
          variant === 'secondary',
        'border-transparent bg-transparent text-[var(--app-dim)] hover:text-[var(--app-ink)]':
          variant === 'ghost',
        'border-[#ff5f5644] bg-transparent text-[var(--color-danger)] hover:border-[var(--color-danger)]':
          variant === 'danger',
      },
    ]"
  >
    <component :is="icon" v-if="icon" :size="size === 'sm' ? 12 : 14" />
    <slot />
  </button>
</template>
