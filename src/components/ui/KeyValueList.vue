<script setup lang="ts">
defineProps<{ items: { label: string; value: string }[] }>()
</script>

<template>
  <dl class="divide-y divide-[var(--app-line)]">
    <div v-for="item in items" :key="item.label" class="flex items-start gap-3 py-1.5">
      <dt class="w-32 shrink-0 text-[11px] tracking-[0.06em] text-[var(--app-muted)] uppercase">
        {{ item.label }}
      </dt>
      <dd class="mono min-w-0 flex-1 break-words text-[12px] text-[var(--app-dim)]">
        {{ item.value || '—' }}
      </dd>
    </div>
  </dl>
</template>
