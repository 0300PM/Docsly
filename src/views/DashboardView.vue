<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import AppPanel from '@/components/ui/AppPanel.vue'
import Badge from '@/components/ui/Badge.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import ProgressBar from '@/components/ui/ProgressBar.vue'
import StatCard from '@/components/ui/StatCard.vue'
import {
  Activity,
  ArrowRight,
  Bot,
  CheckSquare,
  FileText,
  Plus,
} from '@/components/ui/icon-registry'
import { PRIORITY_LABEL } from '@/domain/labels'
import {
  formatDateTime,
  isOverdue,
  money,
  pipelineTotals,
  relativeTime,
  sortTasks,
  taskCompletion,
} from '@/domain/metrics'
import type { TaskItem } from '@/domain/models'
import { useSettingsStore } from '@/stores/settings'
import { useWorkspaceStore } from '@/stores/workspace'

const workspace = useWorkspaceStore()
const settings = useSettingsStore()
const router = useRouter()

const locale = computed(() => settings.settings.locale)
const currency = computed(() => settings.settings.currency)

const openTasks = computed(() =>
  sortTasks(
    workspace.data.tasks.filter(
      (task) => task.status !== 'completed' && task.status !== 'cancelled',
    ),
  ),
)
const todayTasks = computed(() => openTasks.value.slice(0, 6))
const overdue = computed(() => openTasks.value.filter(isOverdue))
const completion = computed(() => taskCompletion(workspace.data.tasks))
const pipeline = computed(() => pipelineTotals(workspace.data.pipeline))
const unread = computed(() => workspace.data.inbox.filter((message) => !message.read).length)
const pinnedNotes = computed(() => workspace.data.notes.filter((note) => note.pinned).slice(0, 3))
const recentNotes = computed(() =>
  [...workspace.data.notes].sort((a, b) => b.updatedAt.localeCompare(a.updatedAt)).slice(0, 4),
)
const activity = computed(() => workspace.data.activity.slice(0, 6))
const activeThreads = computed(() => workspace.data.threads.slice(0, 3))

const taskTone = (task: TaskItem) =>
  task.priority === 'critical' || isOverdue(task)
    ? 'danger'
    : task.priority === 'high'
      ? 'accent'
      : 'neutral'

const complete = (task: TaskItem) => {
  workspace.update('tasks', task.id, { status: 'completed' })
  workspace.log('task', 'Ukończono zadanie', task.title)
}
</script>

<template>
  <div class="mx-auto flex w-full max-w-6xl flex-col gap-3 p-3 sm:p-4">
    <section class="grid grid-cols-2 gap-3 lg:grid-cols-4" aria-label="Podsumowanie">
      <StatCard
        label="Zadania otwarte"
        :value="openTasks.length"
        :delta="`${overdue.length} po terminie`"
        :tone="overdue.length ? 'danger' : 'neutral'"
      />
      <StatCard
        label="Ukończenie"
        :value="`${completion}%`"
        :delta="`${workspace.data.tasks.length} zadań łącznie`"
        tone="accent"
      />
      <StatCard
        label="Pipeline"
        :value="money(pipeline.openValue, currency, locale)"
        :delta="`${pipeline.openCount} szans · ważone ${money(pipeline.weighted, currency, locale)}`"
      />
      <StatCard label="Skrzynka" :value="unread" delta="nieprzeczytane wiadomości" />
    </section>

    <div class="grid gap-3 lg:grid-cols-3">
      <AppPanel
        class="lg:col-span-2"
        title="Na dziś"
        description="Zadania według priorytetu i terminu"
      >
        <template #actions>
          <RouterLink
            to="/zadania"
            class="focus-ring inline-flex items-center gap-1 rounded-sm px-1 text-[12px] text-[var(--app-dim)] hover:text-[var(--app-ink)]"
          >
            Wszystkie <ArrowRight :size="11" aria-hidden="true" />
          </RouterLink>
        </template>

        <ul v-if="todayTasks.length" class="divide-y divide-[var(--app-line)]">
          <li
            v-for="task in todayTasks"
            :key="task.id"
            class="flex items-center gap-3 py-2 first:pt-0 last:pb-0"
          >
            <button
              type="button"
              class="focus-ring grid h-5 w-5 shrink-0 place-items-center rounded-xs border border-[var(--app-line-strong)] hover:border-[var(--color-accent)]"
              :aria-label="`Oznacz jako gotowe: ${task.title}`"
              @click="complete(task)"
            />
            <span class="min-w-0 flex-1 truncate text-[12.5px]">{{ task.title }}</span>
            <Badge :label="PRIORITY_LABEL[task.priority]" :tone="taskTone(task)" />
            <span
              class="mono hidden w-24 shrink-0 text-right text-[11px] text-[var(--app-muted)] sm:block"
            >
              {{ task.dueDate ? formatDateTime(task.dueDate, locale) : '—' }}
            </span>
          </li>
        </ul>
        <EmptyState
          v-else
          title="Brak otwartych zadań"
          description="Dodaj pierwsze zadanie, aby zobaczyć je tutaj."
          :icon="CheckSquare"
          action-label="Dodaj zadanie"
          @action="router.push('/zadania')"
        />
      </AppPanel>

      <div class="flex flex-col gap-3">
        <AppPanel title="Postęp" dense>
          <div class="flex flex-col gap-3">
            <ProgressBar :value="completion" label="Zadania" />
            <ProgressBar :value="pipeline.winRate" label="Skuteczność sprzedaży" tone="neutral" />
          </div>
        </AppPanel>

        <AppPanel title="Przypięte notatki" dense>
          <template #actions>
            <RouterLink
              to="/notatki"
              class="focus-ring rounded-sm px-1 text-[12px] text-[var(--app-dim)] hover:text-[var(--app-ink)]"
            >
              Otwórz
            </RouterLink>
          </template>
          <ul v-if="pinnedNotes.length" class="space-y-2">
            <li v-for="note in pinnedNotes" :key="note.id">
              <RouterLink
                to="/notatki"
                class="focus-ring block rounded-sm border border-[var(--app-line)] px-2.5 py-2 hover:border-[var(--app-line-strong)]"
              >
                <p class="truncate text-[12px] text-[var(--app-ink)]">{{ note.title }}</p>
                <p class="line-clamp-2 text-[11.5px] text-[var(--app-muted)]">
                  {{ note.body || 'Pusta notatka' }}
                </p>
              </RouterLink>
            </li>
          </ul>
          <EmptyState v-else title="Brak przypiętych notatek" :icon="FileText" />
        </AppPanel>
      </div>
    </div>

    <div class="grid gap-3 lg:grid-cols-3">
      <AppPanel title="Ostatnie notatki" description="Sortowane po dacie edycji" dense>
        <ul v-if="recentNotes.length" class="divide-y divide-[var(--app-line)]">
          <li
            v-for="note in recentNotes"
            :key="note.id"
            class="flex items-center justify-between gap-2 py-1.5 first:pt-0 last:pb-0"
          >
            <span class="truncate text-[12px]">{{ note.title }}</span>
            <span class="mono shrink-0 text-[11px] text-[var(--app-muted)]">
              {{ relativeTime(note.updatedAt, locale) }}
            </span>
          </li>
        </ul>
        <EmptyState
          v-else
          title="Brak notatek"
          :icon="Plus"
          action-label="Nowa notatka"
          @action="router.push('/notatki')"
        />
      </AppPanel>

      <AppPanel title="Asystent" description="Ostatnie rozmowy" dense>
        <template #actions>
          <RouterLink
            to="/asystent"
            class="focus-ring rounded-sm px-1 text-[12px] text-[var(--app-dim)] hover:text-[var(--app-ink)]"
          >
            Nowa
          </RouterLink>
        </template>
        <ul v-if="activeThreads.length" class="divide-y divide-[var(--app-line)]">
          <li
            v-for="thread in activeThreads"
            :key="thread.id"
            class="flex items-center justify-between gap-2 py-1.5 first:pt-0 last:pb-0"
          >
            <RouterLink
              to="/asystent"
              class="focus-ring truncate rounded-sm text-[12px] hover:text-[var(--color-accent)]"
            >
              {{ thread.title }}
            </RouterLink>
            <span class="mono shrink-0 text-[11px] text-[var(--app-muted)]">
              {{ relativeTime(thread.updatedAt, locale) }}
            </span>
          </li>
        </ul>
        <EmptyState
          v-else
          title="Brak rozmów"
          :icon="Bot"
          action-label="Zacznij rozmowę"
          @action="router.push('/asystent')"
        />
      </AppPanel>

      <AppPanel title="Aktywność" description="Ostatnie zdarzenia" dense>
        <template #actions>
          <RouterLink
            to="/aktywnosc"
            class="focus-ring rounded-sm px-1 text-[12px] text-[var(--app-dim)] hover:text-[var(--app-ink)]"
          >
            Historia
          </RouterLink>
        </template>
        <ul v-if="activity.length" class="space-y-1.5">
          <li v-for="entry in activity" :key="entry.id" class="flex items-start gap-2">
            <Activity :size="11" class="mt-1 shrink-0 text-[var(--app-muted)]" aria-hidden="true" />
            <p class="min-w-0 flex-1 truncate text-[12px] text-[var(--app-dim)]">
              {{ entry.title }}
            </p>
            <span class="mono shrink-0 text-[11px] text-[var(--app-muted)]">
              {{ relativeTime(entry.createdAt, locale) }}
            </span>
          </li>
        </ul>
        <EmptyState v-else title="Brak zdarzeń" :icon="Activity" />
      </AppPanel>
    </div>

    <p class="pb-2 text-center text-[11.5px] text-[var(--app-muted)]">
      <RouterLink to="/dokumenty" class="focus-ring rounded-sm hover:text-[var(--app-ink)]">
        Zarządzaj dokumentami
      </RouterLink>
      <span class="mx-2" aria-hidden="true">·</span>
      <span
        >Skróty: <kbd class="mono">g</kbd> + litera, <kbd class="mono">Ctrl K</kbd> — szukaj</span
      >
    </p>
  </div>
</template>
