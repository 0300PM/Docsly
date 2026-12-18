<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppPanel from '@/components/ui/AppPanel.vue'
import Badge from '@/components/ui/Badge.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import SearchField from '@/components/ui/SearchField.vue'
import SegmentedTabs from '@/components/ui/SegmentedTabs.vue'
import PageHeader from '@/components/ui/PageHeader.vue'
import { Notebook, Pin, Plus, Trash } from '@/components/ui/icon-registry'
import { matches, relativeTime } from '@/domain/metrics'
import type { Note } from '@/domain/models'
import { useSettingsStore } from '@/stores/settings'
import { useWorkspaceStore } from '@/stores/workspace'

const workspace = useWorkspaceStore()
const settings = useSettingsStore()

const query = ref('')
const scope = ref('all')
const selectedId = ref<string | null>(null)
const tagInput = ref('')

const notes = computed(() =>
  [...workspace.data.notes].sort((a, b) => {
    if (a.pinned !== b.pinned) return a.pinned ? -1 : 1
    return b.updatedAt.localeCompare(a.updatedAt)
  }),
)

const countsByFolder = computed(() => {
  const counts = new Map<string, number>()
  for (const note of workspace.data.notes)
    counts.set(note.folder, (counts.get(note.folder) ?? 0) + 1)
  return counts
})

const tabs = computed(() => [
  { id: 'all', label: 'Wszystkie', count: workspace.data.notes.length },
  {
    id: 'pinned',
    label: 'Przypięte',
    count: workspace.data.notes.filter((note) => note.pinned).length,
  },
  ...[...countsByFolder.value.keys()].sort().map((folder) => ({
    id: folder,
    label: folder,
    count: countsByFolder.value.get(folder) ?? 0,
  })),
])

const filtered = computed(() =>
  notes.value.filter((note) => {
    const inScope =
      scope.value === 'all' ||
      (scope.value === 'pinned' ? note.pinned : note.folder === scope.value)
    return inScope && matches(query.value, note.title, note.body, note.tags.join(' '))
  }),
)

const selected = computed<Note | null>(
  () =>
    workspace.data.notes.find((note) => note.id === selectedId.value) ?? filtered.value[0] ?? null,
)

watch(
  () => workspace.data.notes.length,
  (length) => {
    if (!length) selectedId.value = null
    else if (!selectedId.value) selectedId.value = workspace.data.notes[0]?.id ?? null
  },
  { immediate: true },
)

const createNote = () => {
  const note = workspace.createNote()
  selectedId.value = note.id
  scope.value = 'all'
  query.value = ''
}

const removeNote = (note: Note) => {
  workspace.remove('notes', note.id)
  selectedId.value = null
}

const patchSelected = (patch: Partial<Note>) => {
  if (!selected.value) return
  workspace.update('notes', selected.value.id, patch)
}

const addTag = () => {
  const value = tagInput.value.trim().toLowerCase()
  if (!value || !selected.value) return
  if (!selected.value.tags.includes(value)) patchSelected({ tags: [...selected.value.tags, value] })
  tagInput.value = ''
}

const removeTag = (tag: string) => {
  if (!selected.value) return
  patchSelected({ tags: selected.value.tags.filter((item) => item !== tag) })
}
</script>

<template>
  <div class="flex h-[calc(100dvh-3rem)] min-h-0 flex-col">
    <div class="shrink-0 px-3 pt-3 sm:px-4">
      <PageHeader
        title="Notatki"
        breadcrumb="Praca"
        description="Baza wiedzy zespołu: foldery, tagi i przypięcia."
      >
        <template #actions>
          <AppButton variant="primary" size="sm" :icon="Plus" @click="createNote">
            Nowa notatka
          </AppButton>
        </template>
      </PageHeader>
    </div>
    <div class="flex min-h-0 flex-1">
      <section
        class="flex w-full max-w-[340px] shrink-0 flex-col border-r border-[var(--app-line)] md:w-[340px]"
        aria-label="Lista notatek"
      >
        <div class="flex flex-col gap-2 border-b border-[var(--app-line)] p-2.5">
          <div class="flex items-center gap-2">
            <SearchField v-model="query" placeholder="Szukaj notatek…" class="flex-1" />
            <AppButton
              variant="primary"
              size="sm"
              :icon="Plus"
              aria-label="Nowa notatka"
              @click="createNote"
            />
          </div>
          <SegmentedTabs v-model="scope" :tabs="tabs" label="Filtry notatek" />
        </div>

        <ul class="min-h-0 flex-1 overflow-y-auto">
          <li v-for="note in filtered" :key="note.id">
            <button
              type="button"
              class="focus-ring flex w-full flex-col gap-0.5 border-b border-[var(--app-line)] px-3 py-2 text-left transition-colors"
              :class="
                selected?.id === note.id
                  ? 'bg-[var(--app-raised)]'
                  : 'hover:bg-[var(--app-surface)]'
              "
              :aria-current="selected?.id === note.id ? 'true' : undefined"
              @click="selectedId = note.id"
            >
              <span class="flex items-center gap-1.5">
                <Pin
                  v-if="note.pinned"
                  :size="10"
                  class="shrink-0 text-[var(--color-accent)]"
                  aria-hidden="true"
                />
                <span class="truncate text-[12.5px] font-medium">
                  {{ note.title || 'Bez tytułu' }}
                  <span v-if="note.pinned" class="sr-only">(przypięta)</span>
                </span>
              </span>
              <span class="line-clamp-2 text-[11.5px] leading-snug text-[var(--app-muted)]">
                {{ note.body || 'Pusta notatka' }}
              </span>
              <span class="mono text-[11px] text-[var(--app-muted)]">
                {{ relativeTime(note.updatedAt, settings.settings.locale) }}
              </span>
            </button>
          </li>
          <li v-if="!filtered.length">
            <EmptyState
              title="Brak notatek"
              description="Utwórz pierwszą notatkę, aby zacząć."
              :icon="Notebook"
              action-label="Nowa notatka"
              @action="createNote"
            />
          </li>
        </ul>
      </section>

      <section class="min-w-0 flex-1 overflow-y-auto" aria-label="Edytor notatki">
        <div v-if="selected" class="mx-auto flex w-full max-w-3xl flex-col gap-3 p-4">
          <div class="flex items-start gap-2">
            <label class="sr-only" for="note-title">Tytuł notatki</label>
            <input
              id="note-title"
              class="w-full border-0 bg-transparent text-[20px] font-semibold tracking-tight outline-none"
              :value="selected.title"
              placeholder="Tytuł notatki"
              @input="patchSelected({ title: ($event.target as HTMLInputElement).value })"
            />
            <AppButton
              variant="ghost"
              size="sm"
              :icon="Pin"
              :aria-pressed="selected.pinned"
              :class="selected.pinned ? 'text-[var(--color-accent)]' : ''"
              :aria-label="selected.pinned ? 'Odepnij notatkę' : 'Przypnij notatkę'"
              @click="patchSelected({ pinned: !selected.pinned })"
            />
            <AppButton
              variant="ghost"
              size="sm"
              :icon="Trash"
              aria-label="Usuń notatkę"
              @click="removeNote(selected)"
            />
          </div>

          <div class="flex flex-wrap items-center gap-1.5">
            <button
              v-for="tag in selected.tags"
              :key="tag"
              type="button"
              class="focus-ring rounded-sm"
              :aria-label="`Usuń tag ${tag}`"
              @click="removeTag(tag)"
            >
              <Badge :label="`#${tag}`" />
            </button>
            <label class="sr-only" for="note-tag">Dodaj tag</label>
            <input
              id="note-tag"
              v-model="tagInput"
              class="h-7 w-24 rounded-sm border border-dashed border-[var(--app-line-strong)] bg-transparent px-1.5 text-[11.5px] outline-none focus-visible:border-[var(--app-focus)]"
              placeholder="+ tag"
              @keydown.enter.prevent="addTag"
            />
            <span class="ml-auto flex items-center gap-1 text-[11.5px] text-[var(--app-muted)]">
              <label for="note-folder">Folder:</label>
              <input
                id="note-folder"
                class="w-24 border-b border-[var(--app-line-strong)] bg-transparent text-[11.5px] text-[var(--app-dim)] outline-none focus-visible:border-[var(--app-focus)]"
                :value="selected.folder"
                @change="
                  patchSelected({ folder: ($event.target as HTMLInputElement).value || 'Notatki' })
                "
              />
            </span>
          </div>

          <label class="sr-only" for="note-body">Treść notatki</label>
          <textarea
            id="note-body"
            class="min-h-[60vh] w-full resize-none border-0 bg-transparent font-mono text-[13px] leading-relaxed outline-none"
            :value="selected.body"
            placeholder="Zacznij pisać… Markdown, listy, kod."
            @input="patchSelected({ body: ($event.target as HTMLTextAreaElement).value })"
          />
        </div>

        <AppPanel v-else title="Notatki" description="Wybierz notatkę lub utwórz nową">
          <EmptyState
            title="Nic nie jest wybrane"
            description="Notatki wspierają tagi, foldery i przypinanie."
            :icon="Notebook"
            action-label="Nowa notatka"
            @action="createNote"
          />
        </AppPanel>
      </section>
    </div>
  </div>
</template>
