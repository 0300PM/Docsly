<script setup lang="ts">
import { computed, nextTick, ref, useId } from 'vue'

interface Tab {
  id: string
  label: string
  count?: number
}

const props = withDefaults(defineProps<{ tabs: Tab[]; modelValue: string; label?: string }>(), {
  label: 'Filtry',
})

const emit = defineEmits<{ 'update:modelValue': [value: string] }>()

const baseId = useId()
const buttons = ref<HTMLButtonElement[]>([])

const tabId = (index: number) => `${baseId}-tab-${index}`
const panelId = computed(() => `${baseId}-panel`)
const activeIndex = computed(() => props.tabs.findIndex((tab) => tab.id === props.modelValue))

const focusTab = async (index: number) => {
  const total = props.tabs.length
  if (!total) return
  const next = (index + total) % total
  const target = props.tabs[next]
  if (!target) return
  emit('update:modelValue', target.id)
  await nextTick()
  buttons.value[next]?.focus()
}

const onKeydown = (event: KeyboardEvent, index: number) => {
  if (event.key === 'ArrowRight') {
    event.preventDefault()
    void focusTab(index + 1)
  } else if (event.key === 'ArrowLeft') {
    event.preventDefault()
    void focusTab(index - 1)
  } else if (event.key === 'Home') {
    event.preventDefault()
    void focusTab(0)
  } else if (event.key === 'End') {
    event.preventDefault()
    void focusTab(props.tabs.length - 1)
  }
}
</script>

<template>
  <div class="flex items-center gap-0.5 overflow-x-auto" role="tablist" :aria-label="label">
    <button
      v-for="(tab, index) in tabs"
      :id="tabId(index)"
      :key="tab.id"
      ref="buttons"
      type="button"
      role="tab"
      :aria-selected="modelValue === tab.id"
      :aria-controls="panelId"
      :tabindex="modelValue === tab.id ? 0 : -1"
      class="focus-ring relative shrink-0 rounded-sm px-2.5 py-1.5 text-[12px] transition-colors"
      :class="
        modelValue === tab.id
          ? 'bg-[var(--app-raised)] text-[var(--app-ink)]'
          : 'text-[var(--app-dim)] hover:bg-[var(--app-raised)] hover:text-[var(--app-ink)]'
      "
      @click="emit('update:modelValue', tab.id)"
      @keydown="onKeydown($event, index)"
    >
      {{ tab.label }}
      <span v-if="tab.count !== undefined" class="mono ml-1 text-[11px] text-[var(--app-muted)]">
        <span class="sr-only">—</span>{{ tab.count }}
      </span>
    </button>
    <span :id="panelId" role="tabpanel" :aria-labelledby="tabId(activeIndex)" class="sr-only">
      {{ tabs[activeIndex]?.label }}
    </span>
  </div>
</template>
