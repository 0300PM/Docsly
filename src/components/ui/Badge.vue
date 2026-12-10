<script setup lang="ts">
import type { Component } from 'vue'

withDefaults(
  defineProps<{
    icon?: Component
    label: string
    hint?: string
    tone?: 'neutral' | 'accent' | 'danger'
  }>(),
  { tone: 'neutral' },
)
</script>

<template>
  <span
    class="inline-flex items-center gap-1.5 rounded-sm border px-2 py-0.5 text-[11px] font-medium tracking-wide whitespace-nowrap"
    :class="{
      'border-[var(--app-line-strong)] text-[var(--app-dim)]': tone === 'neutral',
      'border-[#a8ff0055] bg-[#a8ff000d] text-[var(--color-accent)]': tone === 'accent',
      'border-[#ff5f5644] bg-[#ff5f560d] text-[var(--color-danger)]': tone === 'danger',
    }"
  >
    <component :is="icon" v-if="icon" :size="11" />
    {{ label }}
    <span v-if="hint" class="mono text-[10px] text-[var(--app-muted)]">{{ hint }}</span>
  </span>
</template>
