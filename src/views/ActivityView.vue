<script setup lang="ts">
import { computed, ref } from 'vue'
import Badge from '@/components/ui/Badge.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import SearchField from '@/components/ui/SearchField.vue'
import FilterBar from '@/components/ui/FilterBar.vue'
import PageHeader from '@/components/ui/PageHeader.vue'
import SegmentedTabs from '@/components/ui/SegmentedTabs.vue'
import { Activity } from '@/components/ui/icon-registry'
import { formatLongDate, matches, relativeTime } from '@/domain/metrics'
import type { ActivityType } from '@/domain/models'
import { useSettingsStore } from '@/stores/settings'
import { useWorkspaceStore } from '@/stores/workspace'

const workspace = useWorkspaceStore()
const settings = useSettingsStore()

const query = ref('')
const filter = ref('all')

const TYPE_LABEL: Record<ActivityType, string> = {
  call: 'Telefon',
  email: 'E-mail',
  meeting: 'Spotkanie',
  task: 'Zadanie',
  note: 'Notatka',
  deploy: 'Wdrożenie',
}

const tabs = computed(() => [
  { id: 'all', label: 'Wszystko', count: workspace.data.activity.length },
  ...Object.entries(TYPE_LABEL)
    .map(([type, label]) => ({
      id: type,
      label,
      count: workspace.data.activity.filter((entry) => entry.type === type).length,
    }))
    .filter((tab) => tab.count > 0),
])

const entries = computed(() =>
  workspace.data.activity
    .filter((entry) => (filter.value === 'all' ? true : entry.type === filter.value))
    .filter((entry) => matches(query.value, entry.title, entry.detail, entry.actor)),
)

const grouped = computed(() => {
  const buckets = new Map<string, typeof entries.value>()
  for (const entry of entries.value) {
    const key = formatLongDate(entry.createdAt, settings.settings.locale)
    const bucket = buckets.get(key)
    if (bucket) bucket.push(entry)
    else buckets.set(key, [entry])
  }
  return [...buckets.entries()]
})
</script>

<template>
  <div class="flex w-full flex-col gap-3 p-3 sm:p-4">
    <PageHeader
      title="Aktywność"
      breadcrumb="System"
      description="Dziennik zdarzeń przestrzeni — audyt zmian i operacji."
    />
    <FilterBar label="Filtry zdarzeń">
      <SearchField v-model="query" placeholder="Szukaj zdarzeń…" class="w-full max-w-xs" />
      <SegmentedTabs v-model="filter" :tabs="tabs" class="min-w-0 flex-1" label="Typy zdarzeń" />
    </FilterBar>

    <div v-if="grouped.length" class="flex flex-col gap-4">
      <section v-for="[day, items] in grouped" :key="day">
        <h2 class="mb-1.5 text-[11px] tracking-[0.08em] text-[var(--app-muted)] uppercase">
          {{ day }}
        </h2>
        <ol class="relative flex flex-col gap-1.5 border-l border-[var(--app-line)] pl-3">
          <li v-for="entry in items" :key="entry.id" class="relative">
            <span
              class="absolute top-2.5 -left-[17px] h-1.5 w-1.5 rounded-full bg-[var(--app-line-strong)]"
              aria-hidden="true"
            />
            <div
              class="rounded-md border border-[var(--app-line)] bg-[var(--app-surface)] px-3 py-2"
            >
              <div class="flex flex-wrap items-center gap-1.5">
                <span class="text-[12.5px]">{{ entry.title }}</span>
                <Badge :label="TYPE_LABEL[entry.type]" />
                <span class="mono ml-auto text-[11px] text-[var(--app-muted)]">{{
                  relativeTime(entry.createdAt, settings.settings.locale)
                }}</span>
              </div>
              <p v-if="entry.detail" class="mt-0.5 truncate text-[11.5px] text-[var(--app-muted)]">
                {{ entry.detail }}
              </p>
            </div>
          </li>
        </ol>
      </section>
    </div>

    <div v-else class="rounded-md border border-[var(--app-line)] bg-[var(--app-surface)]">
      <EmptyState
        title="Brak zdarzeń"
        description="Aktywność zapisuje się przy każdej zmianie w przestrzeni."
        :icon="Activity"
      />
    </div>
  </div>
</template>
