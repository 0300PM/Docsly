<script setup lang="ts">
import { computed, useId } from 'vue'
import { Command, Search } from './icon-registry'

const props = withDefaults(
  defineProps<{
    modelValue: string
    placeholder?: string
    shortcut?: string
    autofocus?: boolean
    label?: string
  }>(),
  { placeholder: 'Szukaj…', shortcut: '', autofocus: false, label: '' },
)
const emit = defineEmits<{ 'update:modelValue': [value: string] }>()

const inputId = useId()
const parts = computed(() => props.shortcut.split('+').filter(Boolean))
const accessibleLabel = computed(() => props.label || props.placeholder)
</script>

<template>
  <div class="relative flex items-center">
    <label :for="inputId" class="sr-only">{{ accessibleLabel }}</label>
    <Search
      :size="13"
      class="pointer-events-none absolute left-2.5 text-[var(--app-muted)]"
      aria-hidden="true"
    />
    <input
      :id="inputId"
      class="field h-8 pr-14 pl-8"
      type="search"
      :value="modelValue"
      :placeholder="placeholder"
      :autofocus="autofocus"
      autocomplete="off"
      spellcheck="false"
      @input="emit('update:modelValue', ($event.target as HTMLInputElement).value)"
    />
    <span
      v-if="shortcut"
      class="pointer-events-none absolute right-2 flex items-center gap-0.5"
      aria-hidden="true"
    >
      <kbd
        v-for="part in parts"
        :key="part"
        class="mono grid h-4 min-w-4 place-items-center rounded-xs border border-[var(--app-line-strong)] px-1 text-[10px] text-[var(--app-muted)]"
      >
        <Command v-if="part === 'mod'" :size="9" />
        <template v-else>{{ part }}</template>
      </kbd>
    </span>
  </div>
</template>
