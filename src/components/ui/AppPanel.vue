<script setup lang="ts">
withDefaults(
  defineProps<{
    title: string
    description?: string
    actions?: boolean
    dense?: boolean
  }>(),
  { description: '', actions: false, dense: false },
)
</script>

<template>
  <section
    class="flex flex-col overflow-hidden rounded-md border border-[var(--app-line)] bg-[var(--app-surface)]"
  >
    <header
      class="flex items-start justify-between gap-3 border-b border-[var(--app-line)]"
      :class="dense ? 'px-3 py-2' : 'px-4 py-3'"
    >
      <div class="min-w-0">
        <h2 class="text-[13px] font-semibold tracking-tight text-[var(--app-ink)]">{{ title }}</h2>
        <p v-if="description" class="mt-0.5 text-[11.5px] text-[var(--app-muted)]">
          {{ description }}
        </p>
      </div>
      <div v-if="actions || $slots.actions" class="flex shrink-0 items-center gap-1.5">
        <slot name="actions" />
      </div>
    </header>
    <div :class="dense ? 'p-3' : 'p-4'" class="min-h-0 flex-1">
      <slot />
    </div>
  </section>
</template>
