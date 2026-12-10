<script setup lang="ts">
withDefaults(defineProps<{ value: number; label?: string; tone?: 'accent' | 'neutral' }>(), {
  label: '',
  tone: 'accent',
})
</script>

<template>
  <div class="flex flex-col gap-1">
    <div class="flex items-center justify-between text-[11px] text-[var(--app-muted)]">
      <span>{{ label }}</span>
      <span class="mono">{{ value }}%</span>
    </div>
    <div class="h-1 w-full overflow-hidden rounded-full bg-[var(--app-line)]" role="progressbar" :aria-valuenow="value" aria-valuemin="0" aria-valuemax="100">
      <div
        class="h-full rounded-full transition-[width] duration-500 ease-out"
        :class="tone === 'accent' ? 'bg-[var(--color-accent)]' : 'bg-[var(--app-dim)]'"
        :style="{ width: `${Math.min(100, Math.max(0, value))}%` }"
      />
    </div>
  </div>
</template>
