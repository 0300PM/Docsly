<script setup lang="ts">
import type { Component } from 'vue'

withDefaults(
  defineProps<{
    label: string
    value: string | number
    hint?: string
    trend?: string
    trendTone?: 'up' | 'down' | 'flat'
    icon?: Component
    tone?: 'neutral' | 'accent' | 'danger'
    href?: string
  }>(),
  {
    hint: '',
    trend: '',
    trendTone: 'flat',
    icon: undefined,
    tone: 'neutral',
    href: '',
  },
)
</script>

<template>
  <component
    :is="href ? 'RouterLink' : 'div'"
    :to="href || undefined"
    class="focus-ring group flex flex-col gap-1.5 rounded-md border border-[var(--app-line)] bg-[var(--app-surface)] px-3.5 py-3 transition-colors"
    :class="href ? 'hover:border-[var(--app-line-strong)]' : ''"
  >
    <div class="flex items-center gap-1.5">
      <component
        :is="icon"
        v-if="icon"
        :size="12"
        class="text-[var(--app-muted)]"
        aria-hidden="true"
      />
      <p class="text-[10.5px] tracking-[0.1em] text-[var(--app-muted)] uppercase">{{ label }}</p>
    </div>
    <p
      class="mono text-[21px] leading-none font-medium tabular-nums"
      :class="{
        'text-[var(--app-ink)]': tone === 'neutral',
        'text-[var(--color-accent)]': tone === 'accent',
        'text-[var(--color-danger)]': tone === 'danger',
      }"
    >
      {{ value }}
    </p>
    <div class="flex items-center justify-between gap-2">
      <p v-if="hint" class="truncate text-[11px] text-[var(--app-muted)]">{{ hint }}</p>
      <span
        v-if="trend"
        class="mono shrink-0 rounded-xs px-1 text-[10.5px]"
        :class="{
          'text-[var(--color-accent)]': trendTone === 'up',
          'text-[var(--color-danger)]': trendTone === 'down',
          'text-[var(--app-muted)]': trendTone === 'flat',
        }"
      >
        {{ trend }}
      </span>
    </div>
  </component>
</template>
