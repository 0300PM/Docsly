<script setup lang="ts">
import { computed, ref } from 'vue'
import AppButton from '@/components/ui/AppButton.vue'
import Badge from '@/components/ui/Badge.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import SearchField from '@/components/ui/SearchField.vue'
import PageHeader from '@/components/ui/PageHeader.vue'
import SegmentedTabs from '@/components/ui/SegmentedTabs.vue'
import { Check, Inbox, Star, Trash } from '@/components/ui/icon-registry'
import { formatDateTime, initials, matches } from '@/domain/metrics'
import { useSettingsStore } from '@/stores/settings'
import { useWorkspaceStore } from '@/stores/workspace'

const workspace = useWorkspaceStore()
const settings = useSettingsStore()

const query = ref('')
const filter = ref('all')
const selectedId = ref<string | null>(null)

const tabs = computed(() => [
  { id: 'all', label: 'Wszystkie', count: workspace.data.inbox.length },
  {
    id: 'unread',
    label: 'Nieprzeczytane',
    count: workspace.data.inbox.filter((item) => !item.read).length,
  },
  {
    id: 'starred',
    label: 'Ważne',
    count: workspace.data.inbox.filter((item) => item.starred).length,
  },
])

const messages = computed(() =>
  workspace.data.inbox
    .filter((message) => {
      if (filter.value === 'unread') return !message.read
      if (filter.value === 'starred') return message.starred
      return true
    })
    .filter((message) => matches(query.value, message.subject, message.sender, message.body))
    .sort((a, b) => b.receivedAt.localeCompare(a.receivedAt)),
)

const selected = computed(
  () =>
    workspace.data.inbox.find((message) => message.id === selectedId.value) ??
    messages.value[0] ??
    null,
)

const openMessage = (id: string) => {
  selectedId.value = id
  workspace.update('inbox', id, { read: true })
}

const removeSelected = () => {
  const message = selected.value
  if (!message) return
  workspace.remove('inbox', message.id)
  selectedId.value = null
}

const markAllRead = () => {
  workspace.replace(
    'inbox',
    workspace.data.inbox.map((message) => ({ ...message, read: true })),
  )
}
</script>

<template>
  <div class="flex h-[calc(100dvh-3rem)] min-h-0 flex-col">
    <div class="shrink-0 px-3 pt-3 sm:px-4">
      <PageHeader
        title="Skrzynka"
        breadcrumb="Dane"
        description="Sprawy przychodzące: wiadomości, zgłoszenia i reakcje."
      />
    </div>
    <div class="grid min-h-0 flex-1 lg:grid-cols-[380px_1fr]">
      <section class="flex min-h-0 flex-col border-r border-[var(--app-line)]">
        <div class="flex flex-col gap-2 border-b border-[var(--app-line)] p-2.5">
          <div class="flex items-center gap-2">
            <SearchField v-model="query" placeholder="Szukaj wiadomości…" class="flex-1" />
            <AppButton
              size="sm"
              :icon="Check"
              aria-label="Oznacz wszystkie jako przeczytane"
              @click="markAllRead"
            />
          </div>
          <SegmentedTabs v-model="filter" :tabs="tabs" label="Filtry skrzynki" />
        </div>

        <ul class="min-h-0 flex-1 overflow-y-auto">
          <li v-for="message in messages" :key="message.id">
            <button
              type="button"
              class="focus-ring flex w-full gap-2.5 border-b border-[var(--app-line)] px-3 py-2 text-left"
              :class="
                selected?.id === message.id
                  ? 'bg-[var(--app-raised)]'
                  : 'hover:bg-[var(--app-surface)]'
              "
              :aria-current="selected?.id === message.id ? 'true' : undefined"
              @click="openMessage(message.id)"
            >
              <span
                class="mono grid h-6 w-6 shrink-0 place-items-center rounded-sm border border-[var(--app-line-strong)] text-[11px] text-[var(--app-dim)]"
                aria-hidden="true"
              >
                {{ initials(message.sender) }}
              </span>
              <span class="min-w-0 flex-1">
                <span class="flex items-center gap-1.5">
                  <span
                    class="truncate text-[12px]"
                    :class="
                      message.read ? 'text-[var(--app-dim)]' : 'font-medium text-[var(--app-ink)]'
                    "
                  >
                    {{ message.sender }}
                  </span>
                  <Star
                    v-if="message.starred"
                    :size="10"
                    class="shrink-0 text-[var(--color-accent)]"
                    aria-hidden="true"
                  />
                  <span v-if="message.starred" class="sr-only">Ważna</span>
                  <span v-if="!message.read" class="sr-only">Nieprzeczytana</span>
                  <span class="mono ml-auto shrink-0 text-[11px] text-[var(--app-muted)]">
                    {{ formatDateTime(message.receivedAt, settings.settings.locale) }}
                  </span>
                </span>
                <span
                  class="block truncate text-[11.5px]"
                  :class="message.read ? 'text-[var(--app-muted)]' : 'text-[var(--app-dim)]'"
                >
                  {{ message.subject }}
                </span>
                <span class="line-clamp-1 text-[11.5px] text-[var(--app-muted)]">{{
                  message.preview
                }}</span>
              </span>
            </button>
          </li>
          <li v-if="!messages.length">
            <EmptyState
              title="Brak wiadomości"
              description="Skrzynka zbiera sprawy wymagające odpowiedzi."
              :icon="Inbox"
            />
          </li>
        </ul>
      </section>

      <section class="min-h-0 overflow-y-auto">
        <article v-if="selected" class="mx-auto flex w-full max-w-3xl flex-col gap-3 p-4">
          <header
            class="flex flex-wrap items-start justify-between gap-2 border-b border-[var(--app-line)] pb-3"
          >
            <div class="min-w-0">
              <h2 class="text-[15px] font-semibold">{{ selected.subject }}</h2>
              <p class="text-[11.5px] text-[var(--app-muted)]">
                {{ selected.sender }} ·
                {{ formatDateTime(selected.receivedAt, settings.settings.locale) }}
              </p>
            </div>
            <div class="flex items-center gap-1.5">
              <Badge v-if="!selected.read" label="Nowa" tone="accent" />
              <AppButton
                size="sm"
                :icon="Star"
                :aria-pressed="selected.starred"
                :aria-label="selected.starred ? 'Oznacz jako nieważną' : 'Oznacz jako ważną'"
                :class="selected.starred ? 'text-[var(--color-accent)]' : ''"
                @click="workspace.update('inbox', selected.id, { starred: !selected.starred })"
              />
              <AppButton
                size="sm"
                variant="ghost"
                :icon="Trash"
                aria-label="Usuń wiadomość"
                @click="removeSelected"
              />
            </div>
          </header>
          <p class="text-[13px] leading-relaxed whitespace-pre-wrap text-[var(--app-dim)]">
            {{ selected.body || selected.preview }}
          </p>
        </article>
        <div v-else class="p-4">
          <EmptyState
            title="Nic nie jest wybrane"
            description="Wybierz wiadomość z listy."
            :icon="Inbox"
          />
        </div>
      </section>
    </div>
  </div>
</template>
