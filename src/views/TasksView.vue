<script setup lang="ts">
import { computed, ref } from 'vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppField from '@/components/ui/AppField.vue'
import AppModal from '@/components/ui/AppModal.vue'
import Badge from '@/components/ui/Badge.vue'
import BulkActions from '@/components/ui/BulkActions.vue'
import DataTable from '@/components/ui/DataTable.vue'
import type { Column } from '@/components/ui/DataTable.vue'
import DrawerPanel from '@/components/ui/DrawerPanel.vue'
import FilterBar from '@/components/ui/FilterBar.vue'
import KeyValueList from '@/components/ui/KeyValueList.vue'
import MetricCard from '@/components/ui/MetricCard.vue'
import PageHeader from '@/components/ui/PageHeader.vue'
import SearchField from '@/components/ui/SearchField.vue'
import SegmentedTabs from '@/components/ui/SegmentedTabs.vue'
import { Plus, Trash } from '@/components/ui/icon-registry'
import { PRIORITY_LABEL, TASK_STATUS_LABEL } from '@/domain/labels'
import {
  formatDate,
  formatDateTime,
  isDueToday,
  isOverdue,
  matches,
  relativeTime,
  sortTasks,
  taskCompletion,
} from '@/domain/metrics'
import type { Priority, TaskItem, TaskStatus } from '@/domain/models'
import { useSettingsStore } from '@/stores/settings'
import { useWorkspaceStore } from '@/stores/workspace'

const workspace = useWorkspaceStore()
const settings = useSettingsStore()
const locale = computed(() => settings.settings.locale)

const query = ref('')
const filter = ref('open')
const creating = ref(false)
const selected = ref<string[]>([])
const detailId = ref('')
const detailOpen = computed(() => Boolean(detailId.value))
const detail = computed(() => tasks.value.find((task) => task.id === detailId.value) ?? null)

const columns: Column[] = [
  { key: 'title', label: 'Zadanie', width: '38%' },
  { key: 'status', label: 'Status', width: '132px' },
  { key: 'priority', label: 'Priorytet', width: '116px', hideBelow: 'md' },
  { key: 'dueDate', label: 'Termin', width: '140px', hideBelow: 'sm', mono: true },
  { key: 'tags', label: 'Tagi', hideBelow: 'lg' },
]

const form = ref({
  title: '',
  description: '',
  priority: 'medium' as Priority,
  dueDate: '',
  tags: '',
})

const tasks = computed(() => workspace.data.tasks)

const tabs = computed(() => [
  {
    id: 'open',
    label: 'Otwarte',
    count: tasks.value.filter((task) => task.status === 'pending' || task.status === 'in-progress')
      .length,
  },
  { id: 'today', label: 'Dziś', count: tasks.value.filter(isDueToday).length },
  { id: 'overdue', label: 'Po terminie', count: tasks.value.filter(isOverdue).length },
  { id: 'all', label: 'Wszystkie', count: tasks.value.length },
  {
    id: 'done',
    label: 'Gotowe',
    count: tasks.value.filter((task) => task.status === 'completed').length,
  },
])

const visible = computed(() => {
  const byScope = sortTasks(tasks.value).filter((task) => {
    if (filter.value === 'open') return task.status === 'pending' || task.status === 'in-progress'
    if (filter.value === 'today') return isDueToday(task)
    if (filter.value === 'overdue') return isOverdue(task)
    if (filter.value === 'done') return task.status === 'completed'
    return true
  })
  return byScope.filter((task) =>
    matches(query.value, task.title, task.description, task.tags.join(' ')),
  )
})

const completion = computed(() => taskCompletion(tasks.value))
const openCount = computed(() => tabs.value[0]?.count ?? 0)
const overdueCount = computed(() => tabs.value[2]?.count ?? 0)

const detailItems = computed(() => {
  const task = detail.value
  if (!task) return []
  return [
    { label: 'Status', value: TASK_STATUS_LABEL[task.status] },
    { label: 'Priorytet', value: PRIORITY_LABEL[task.priority] },
    { label: 'Termin', value: task.dueDate ? formatDateTime(task.dueDate, locale.value) : '' },
    { label: 'Utworzono', value: formatDateTime(task.createdAt, locale.value) },
    { label: 'Edycja', value: relativeTime(task.updatedAt, locale.value) },
    { label: 'Tagi', value: task.tags.map((tag) => `#${tag}`).join(' ') },
  ]
})

const clearSelection = () => {
  selected.value = []
}

const completeSelected = () => {
  for (const taskId of selected.value) workspace.update('tasks', taskId, { status: 'completed' })
  workspace.log('task', 'Ukończono zadania', `${selected.value.length} pozycji`)
  clearSelection()
}

const removeSelected = () => {
  for (const taskId of selected.value) workspace.remove('tasks', taskId)
  workspace.log('task', 'Usunięto zadania', `${selected.value.length} pozycji`)
  clearSelection()
}

const createTask = () => {
  const title = form.value.title.trim()
  if (!title) return
  workspace.add('tasks', {
    title,
    description: form.value.description.trim(),
    priority: form.value.priority,
    status: 'pending' as TaskStatus,
    tags: form.value.tags
      .split(',')
      .map((tag) => tag.trim().toLowerCase())
      .filter(Boolean),
    dueDate: form.value.dueDate ? new Date(form.value.dueDate).toISOString() : null,
  } as Omit<TaskItem, 'id' | 'createdAt' | 'updatedAt'>)
  workspace.log('task', 'Dodano zadanie', title)
  creating.value = false
  form.value = { title: '', description: '', priority: 'medium', dueDate: '', tags: '' }
}

const cycleStatus = (task: TaskItem) => {
  const order: TaskStatus[] = ['pending', 'in-progress', 'completed']
  const next = order[(order.indexOf(task.status) + 1) % order.length] ?? 'pending'
  workspace.update('tasks', task.id, { status: next })
  if (next === 'completed') workspace.log('task', 'Ukończono zadanie', task.title)
}

const priorityTone = (priority: Priority) =>
  priority === 'critical' ? 'danger' : priority === 'high' ? 'accent' : 'neutral'

const statusHint = (task: TaskItem) =>
  `Zmień status zadania: ${task.title}. Obecnie: ${TASK_STATUS_LABEL[task.status]}`
</script>

<template>
  <div class="flex w-full flex-col gap-3 p-3 sm:p-4">
    <PageHeader
      title="Zadania"
      breadcrumb="Praca"
      description="Kolejka pracy zespołu: priorytety, terminy i statusy. Zaznacz wiersze, aby wykonać akcje masowe."
    >
      <template #actions>
        <AppButton variant="primary" size="sm" :icon="Plus" @click="creating = true">
          Nowe zadanie
        </AppButton>
      </template>
    </PageHeader>

    <section class="grid grid-cols-2 gap-2.5 lg:grid-cols-4" aria-label="Wskaźniki zadań">
      <MetricCard label="Otwarte" :value="openCount" hint="do zrobienia i w toku" tone="accent" />
      <MetricCard
        label="Po terminie"
        :value="overdueCount"
        hint="wymagają reakcji"
        :tone="overdueCount ? 'danger' : 'neutral'"
      />
      <MetricCard
        label="Ukończenie"
        :value="`${completion}%`"
        :hint="`${tasks.length} zadań łącznie`"
      />
      <MetricCard label="Wybrane" :value="selected.length" hint="zaznaczone w tabeli" />
    </section>

    <FilterBar label="Filtry zadań">
      <SearchField v-model="query" placeholder="Szukaj zadań…" class="w-full max-w-xs" />
      <SegmentedTabs v-model="filter" :tabs="tabs" class="min-w-0 flex-1" label="Zakres zadań" />
    </FilterBar>

    <DataTable
      v-model:selected="selected"
      :rows="visible"
      :columns="columns"
      selectable
      empty-title="Brak zadań w tym widoku"
      empty-description="Zmień filtr albo dodaj pierwsze zadanie."
      @row-click="(task) => (detailId = task.id)"
    >
      <template #cell-title="{ row }">
        <div class="min-w-0">
          <p
            class="truncate text-[13px]"
            :class="
              row.status === 'completed'
                ? 'text-[var(--app-muted)] line-through'
                : 'text-[var(--app-ink)]'
            "
          >
            {{ row.title }}
          </p>
          <p
            v-if="row.description"
            class="mt-0.5 line-clamp-1 text-[11.5px] text-[var(--app-muted)]"
          >
            {{ row.description }}
          </p>
        </div>
      </template>
      <template #cell-status="{ row }">
        <button
          type="button"
          class="focus-ring rounded-sm text-left"
          :aria-label="statusHint(row)"
          @click.stop="cycleStatus(row)"
        >
          <Badge
            :label="TASK_STATUS_LABEL[row.status]"
            :tone="row.status === 'completed' ? 'accent' : 'neutral'"
          />
        </button>
      </template>
      <template #cell-priority="{ row }">
        <Badge :label="PRIORITY_LABEL[row.priority]" :tone="priorityTone(row.priority)" />
      </template>
      <template #cell-dueDate="{ row }">
        <span :class="isOverdue(row) ? 'text-[var(--color-danger)]' : ''">
          {{ row.dueDate ? formatDate(row.dueDate) : '—' }}
        </span>
      </template>
      <template #cell-tags="{ row }">
        <span class="mono truncate text-[11px] text-[var(--app-muted)]">
          {{ row.tags.map((tag) => `#${tag}`).join(' ') || '—' }}
        </span>
      </template>
      <template #footer>
        <span class="mono text-[11px] text-[var(--app-muted)]">
          {{ visible.length }} z {{ tasks.length }} zadań
        </span>
        <button
          type="button"
          class="focus-ring rounded-sm text-[11.5px] text-[var(--app-dim)] hover:text-[var(--app-ink)]"
          @click="selected = visible.map((task) => task.id)"
        >
          Zaznacz widoczne
        </button>
      </template>
    </DataTable>

    <BulkActions :count="selected.length" @clear="clearSelection">
      <AppButton size="sm" @click="completeSelected">Oznacz jako gotowe</AppButton>
      <AppButton size="sm" variant="danger" :icon="Trash" @click="removeSelected"> Usuń </AppButton>
    </BulkActions>

    <DrawerPanel
      :open="detailOpen"
      :title="detail?.title ?? 'Zadanie'"
      description="Szczegóły zadania"
      @close="detailId = ''"
    >
      <div v-if="detail" class="flex flex-col gap-3">
        <p class="text-[12.5px] leading-relaxed text-[var(--app-dim)]">
          {{ detail.description || 'Brak opisu.' }}
        </p>
        <KeyValueList :items="detailItems" />
        <div class="flex flex-wrap gap-1.5">
          <Badge :label="PRIORITY_LABEL[detail.priority]" :tone="priorityTone(detail.priority)" />
          <Badge :label="TASK_STATUS_LABEL[detail.status]" />
          <Badge v-if="isOverdue(detail)" label="Po terminie" tone="danger" />
        </div>
      </div>
      <template #footer>
        <AppButton size="sm" @click="detailId = ''">Zamknij</AppButton>
        <AppButton
          v-if="detail"
          size="sm"
          variant="primary"
          @click="
            workspace.update('tasks', detail.id, {
              status: detail.status === 'completed' ? 'pending' : 'completed',
            })
          "
        >
          {{ detail.status === 'completed' ? 'Wznów' : 'Ukończ' }}
        </AppButton>
      </template>
    </DrawerPanel>

    <AppModal
      :open="creating"
      title="Nowe zadanie"
      description="Priorytet, termin i tagi"
      @close="creating = false"
    >
      <form class="flex flex-col gap-3" @submit.prevent="createTask">
        <AppField
          v-model="form.title"
          label="Tytuł"
          placeholder="np. Wdrożyć endpoint /api/notes"
          required
        />
        <AppField
          v-model="form.description"
          label="Opis"
          :rows="3"
          placeholder="Szczegóły, kryteria akceptacji"
        />
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="label" for="task-priority">Priorytet</label>
            <select id="task-priority" v-model="form.priority" class="field">
              <option v-for="(label, key) in PRIORITY_LABEL" :key="key" :value="key">
                {{ label }}
              </option>
            </select>
          </div>
          <AppField v-model="form.dueDate" label="Termin" type="date" />
        </div>
        <AppField
          v-model="form.tags"
          label="Tagi"
          placeholder="backend, api"
          hint="Oddziel przecinkiem"
        />
        <div class="flex justify-end gap-2 pt-1">
          <AppButton @click="creating = false">Anuluj</AppButton>
          <AppButton variant="primary" type="submit">Dodaj</AppButton>
        </div>
      </form>
    </AppModal>
  </div>
</template>
