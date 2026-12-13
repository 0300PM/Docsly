<script setup lang="ts">
withDefaults(
  defineProps<{
    label: string
    value: string | number
    delta?: string
    tone?: 'neutral' | 'accent' | 'danger'
  }>(),
  { delta: '', tone: 'neutral' },
)
</script>

<template>
  <div class="rounded-md border border-[var(--app-line)] bg-[var(--app-surface)] px-4 py-3">
    <p class="text-[11px] tracking-[0.08em] text-[var(--app-muted)] uppercase">{{ label }}</p>
    <p
      class="mono mt-1.5 text-[20px] leading-none font-medium"
      :class="{
        'text-[var(--app-ink)]': tone === 'neutral',
        'text-[var(--color-accent)]': tone === 'accent',
        'text-[var(--color-danger)]': tone === 'danger',
      }"
    >
      {{ value }}
    </p>
    <p v-if="delta" class="mt-1.5 text-[11px] text-[var(--app-muted)]">{{ delta }}</p>
  </div>
</template>
