<script setup lang="ts">
withDefaults(defineProps<{ label?: string }>(), { label: 'Filtry' })
</script>

<template>
  <div
    class="flex flex-wrap items-center gap-2 rounded-md border border-[var(--app-line)] bg-[var(--app-surface)] px-2.5 py-2"
    role="group"
    :aria-label="label"
  >
    <slot />
  </div>
</template>
