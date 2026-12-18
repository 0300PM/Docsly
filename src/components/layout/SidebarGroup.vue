<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import type { NavItem } from '@/router/navigation'
import { ArrowRight } from '@/components/ui/icon-registry'
import SidebarLink from './SidebarLink.vue'

const props = defineProps<{ title: string; items: NavItem[] }>()

const route = useRoute()
const storageKey = computed(() => `docsly.nav.${props.title}`)
const containsActive = computed(() => props.items.some((item) => item.name === route.name))
const stored = localStorage.getItem(storageKey.value)
const open = ref(stored ? stored === 'open' : true)

watch(open, (value) => localStorage.setItem(storageKey.value, value ? 'open' : 'closed'))
watch(containsActive, (value) => {
  if (value) open.value = true
})
</script>

<template>
  <div class="mb-2">
    <button
      type="button"
      class="focus-ring flex w-full items-center gap-1.5 rounded-sm px-2 py-1 text-[11px] tracking-[0.12em] text-[var(--app-muted)] uppercase hover:text-[var(--app-dim)]"
      :aria-expanded="open"
      @click="open = !open"
    >
      <ArrowRight
        :size="10"
        class="transition-transform"
        :class="open ? 'rotate-90' : ''"
        aria-hidden="true"
      />
      <span class="flex-1 text-left">{{ title }}</span>
      <span class="mono text-[10px] text-[var(--app-muted)]">{{ items.length }}</span>
    </button>
    <ul v-show="open" class="space-y-px pt-0.5">
      <li v-for="item in items" :key="item.name">
        <SidebarLink
          :name="item.name"
          :path="item.path"
          :label="item.label"
          :icon="item.icon"
          nested
        />
      </li>
    </ul>
  </div>
</template>
