<script setup lang="ts">
withDefaults(
  defineProps<{
    title: string
    description?: string
    breadcrumb?: string
  }>(),
  { description: '', breadcrumb: '' },
)
</script>

<template>
  <div
    class="flex flex-wrap items-end justify-between gap-3 border-b border-[var(--app-line)] pb-3"
  >
    <div class="min-w-0">
      <nav
        v-if="breadcrumb"
        class="mono mb-1 text-[10.5px] text-[var(--app-muted)]"
        aria-label="Ścieżka"
      >
        <RouterLink to="/" class="focus-ring rounded-xs hover:text-[var(--app-dim)]"
          >Docsly</RouterLink
        >
        <span class="mx-1" aria-hidden="true">/</span>
        <span class="text-[var(--app-dim)]">{{ breadcrumb }}</span>
      </nav>
      <h1 class="truncate text-[17px] font-semibold tracking-tight text-[var(--app-ink)]">
        {{ title }}
      </h1>
      <p v-if="description" class="mt-0.5 max-w-2xl text-[12px] text-[var(--app-muted)]">
        {{ description }}
      </p>
    </div>
    <div v-if="$slots.actions" class="flex shrink-0 flex-wrap items-center gap-2">
      <slot name="actions" />
    </div>
  </div>
</template>
