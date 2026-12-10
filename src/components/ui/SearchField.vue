<script setup lang="ts">
import { computed } from 'vue'
import { Command, Search } from './icon-registry'

const props = withDefaults(
  defineProps<{ modelValue: string; placeholder?: string; shortcut?: string; autofocus?: boolean }>(),
  { placeholder: 'Szukaj…', shortcut: '', autofocus: false },
)
const emit = defineEmits<{ 'update:modelValue': [value: string] }>()

const parts = computed(() => props.shortcut.split('+').filter(Boolean))
</script>

<template>
  <label class="relative flex items-center">
    <Search :size="13" class="pointer-events-none absolute left-2.5 text-[var(--app-muted)]" />
    <input
      class="field h-8 pl-8"
      type="search"
      :value="modelValue"
      :placeholder="placeholder"
      :autofocus="autofocus"
      :aria-label="placeholder"
      @input="emit('update:modelValue', ($event.target as HTMLInputElement).value)"
    />
    <span v-if="shortcut" class="pointer-events-none absolute right-2 flex items-center gap-0.5">
      <kbd
        v-for="part in parts"
        :key="part"
        class="mono grid h-4 min-w-4 place-items-center rounded-xs border border-[var(--app-line-strong)] px-1 text-[10px] text-[var(--app-muted)]"
      >
        <Command v-if="part === 'mod'" :size="9" />
        <template v-else>{{ part }}</template>
      </kbd>
    </span>
  </label>
</template>
