<script setup lang="ts">
import { computed, useId } from 'vue'

const props = withDefaults(
  defineProps<{ value: number; label?: string; tone?: 'accent' | 'neutral' }>(),
  {
    label: '',
    tone: 'accent',
  },
)

const id = useId()
const clamped = computed(() => Math.min(100, Math.max(0, Math.round(props.value))))
const labelId = computed(() => (props.label ? `${id}-label` : undefined))
</script>

<template>
  <div class="flex flex-col gap-1">
    <div class="flex items-center justify-between text-[11.5px] text-[var(--app-muted)]">
      <span :id="labelId">{{ label }}</span>
      <span class="mono" aria-hidden="true">{{ clamped }}%</span>
    </div>
    <div
      class="h-1.5 w-full overflow-hidden rounded-full bg-[var(--app-line)]"
      role="progressbar"
      :aria-valuenow="clamped"
      aria-valuemin="0"
      aria-valuemax="100"
      :aria-labelledby="labelId"
      :aria-label="label ? undefined : 'Postęp'"
    >
      <div
        class="h-full rounded-full transition-[width] duration-500 ease-out motion-reduce:transition-none"
        :class="tone === 'accent' ? 'bg-[var(--color-accent)]' : 'bg-[var(--app-dim)]'"
        :style="{ width: `${clamped}%` }"
      />
    </div>
  </div>
</template>
