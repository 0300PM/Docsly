<script setup lang="ts">
import type { Component } from 'vue'
import { useRoute } from 'vue-router'

defineProps<{
  name: string
  path: string
  label: string
  icon?: Component
  nested?: boolean
}>()

const route = useRoute()
</script>

<template>
  <RouterLink
    :to="path"
    class="focus-ring group flex items-center gap-2 rounded-sm py-1.5 pr-2 transition-colors"
    :class="[
      nested ? 'pl-7 text-[12px]' : 'pl-2 text-[12.5px]',
      route.name === name
        ? 'bg-[var(--app-raised)] text-[var(--app-ink)]'
        : 'text-[var(--app-dim)] hover:bg-[var(--app-raised)] hover:text-[var(--app-ink)]',
    ]"
    :aria-current="route.name === name ? 'page' : undefined"
  >
    <component
      :is="icon"
      v-if="icon"
      :size="14"
      class="shrink-0"
      :class="route.name === name ? 'text-[var(--color-accent)]' : 'text-[var(--app-muted)]'"
    />
    <span class="flex-1 truncate">{{ label }}</span>
    <span
      v-if="route.name === name"
      class="h-1 w-1 shrink-0 rounded-full bg-[var(--color-accent)]"
    />
  </RouterLink>
</template>
