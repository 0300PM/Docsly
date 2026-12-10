<script setup lang="ts">
defineProps<{
  tabs: { id: string; label: string; count?: number }[]
  modelValue: string
}>()
const emit = defineEmits<{ 'update:modelValue': [value: string] }>()
</script>

<template>
  <div class="flex items-center gap-0.5 overflow-x-auto" role="tablist">
    <button
      v-for="tab in tabs"
      :key="tab.id"
      type="button"
      role="tab"
      :aria-selected="modelValue === tab.id"
      class="focus-ring relative shrink-0 rounded-sm px-2.5 py-1 text-[12px] transition-colors"
      :class="
        modelValue === tab.id
          ? 'bg-[var(--app-raised)] text-[var(--app-ink)]'
          : 'text-[var(--app-muted)] hover:text-[var(--app-dim)]'
      "
      @click="emit('update:modelValue', tab.id)"
    >
      {{ tab.label }}
      <span v-if="tab.count !== undefined" class="mono ml-1 text-[10.5px] text-[var(--app-muted)]">{{ tab.count }}</span>
    </button>
  </div>
</template>
