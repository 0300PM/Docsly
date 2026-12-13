<script setup lang="ts">
import { computed, ref } from 'vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppField from '@/components/ui/AppField.vue'
import AppModal from '@/components/ui/AppModal.vue'
import Badge from '@/components/ui/Badge.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import ProgressBar from '@/components/ui/ProgressBar.vue'
import SearchField from '@/components/ui/SearchField.vue'
import SegmentedTabs from '@/components/ui/SegmentedTabs.vue'
import { Check, CheckSquare, Plus, Trash } from '@/components/ui/icon-registry'
import { PRIORITY_LABEL, TASK_STATUS_LABEL } from '@/domain/labels'
import {
  formatDate,
  isDueToday,
  isOverdue,
  matches,
  sortTasks,
  taskCompletion,
} from '@/domain/metrics'
import type { Priority, TaskItem, TaskStatus } from '@/domain/models'
import { useWorkspaceStore } from '@/stores/workspace'

const workspace = useWorkspaceStore()

const query = ref('')
const filter = ref('open')
const creating = ref(false)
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
  <div class="mx-auto flex w-full max-w-5xl flex-col gap-3 p-3 sm:p-4">
    <div class="flex flex-wrap items-center gap-2">
      <SearchField v-model="query" placeholder="Szukaj zadań…" class="w-full max-w-xs" />
      <SegmentedTabs v-model="filter" :tabs="tabs" class="min-w-0 flex-1" label="Filtry zadań" />
      <AppButton variant="primary" size="sm" :icon="Plus" @click="creating = true"
        >Zadanie</AppButton
      >
    </div>

    <div class="rounded-md border border-[var(--app-line)] bg-[var(--app-surface)] px-4 py-3">
      <ProgressBar :value="completion" label="Ukończenie wszystkich zadań" />
    </div>

    <ul v-if="visible.length" class="flex flex-col gap-1.5">
      <li
        v-for="task in visible"
        :key="task.id"
        class="group flex items-start gap-2.5 rounded-md border border-[var(--app-line)] bg-[var(--app-surface)] px-3 py-2.5"
      >
        <button
          type="button"
          class="focus-ring mt-0.5 grid h-5 w-5 shrink-0 place-items-center rounded-xs border transition-colors"
          :class="
            task.status === 'completed'
              ? 'border-[var(--color-accent)] bg-[var(--color-accent)] text-[#0a0a0a]'
              : task.status === 'in-progress'
                ? 'border-[var(--color-accent)]'
                : 'border-[var(--app-line-strong)] hover:border-[var(--app-muted)]'
          "
          :aria-label="statusHint(task)"
          @click="cycleStatus(task)"
        >
          <Check v-if="task.status === 'completed'" :size="10" :stroke="3" aria-hidden="true" />
        </button>

        <div class="min-w-0 flex-1">
          <p
            class="text-[13px] leading-snug"
            :class="
              task.status === 'completed'
                ? 'text-[var(--app-muted)] line-through'
                : 'text-[var(--app-ink)]'
            "
          >
            {{ task.title }}
          </p>
          <p
            v-if="task.description"
            class="mt-0.5 line-clamp-2 text-[12px] text-[var(--app-muted)]"
          >
            {{ task.description }}
          </p>
          <div class="mt-1 flex flex-wrap items-center gap-1.5">
            <Badge :label="PRIORITY_LABEL[task.priority]" :tone="priorityTone(task.priority)" />
            <Badge :label="TASK_STATUS_LABEL[task.status]" />
            <Badge v-if="isOverdue(task)" label="Po terminie" tone="danger" />
            <Badge v-if="task.dueDate" :label="formatDate(task.dueDate)" />
            <Badge v-for="tag in task.tags" :key="tag" :label="`#${tag}`" />
          </div>
        </div>

        <label class="sr-only" :for="`priority-${task.id}`"
          >Priorytet zadania {{ task.title }}</label
        >
        <select
          :id="`priority-${task.id}`"
          class="field h-8 w-auto shrink-0 text-[12px]"
          :value="task.priority"
          @change="
            workspace.update('tasks', task.id, {
              priority: ($event.target as HTMLSelectElement).value as Priority,
            })
          "
        >
          <option v-for="(label, key) in PRIORITY_LABEL" :key="key" :value="key">
            {{ label }}
          </option>
        </select>

        <button
          type="button"
          class="focus-ring grid h-8 w-8 shrink-0 place-items-center rounded-sm text-[var(--app-muted)] hover:text-[var(--color-danger)]"
          :aria-label="`Usuń zadanie ${task.title}`"
          @click="workspace.remove('tasks', task.id)"
        >
          <Trash :size="12" aria-hidden="true" />
        </button>
      </li>
    </ul>

    <div v-else class="rounded-md border border-[var(--app-line)] bg-[var(--app-surface)]">
      <EmptyState
        title="Brak zadań w tym widoku"
        description="Zadania sortują się według priorytetu i terminu."
        :icon="CheckSquare"
        action-label="Dodaj zadanie"
        @action="creating = true"
      />
    </div>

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
