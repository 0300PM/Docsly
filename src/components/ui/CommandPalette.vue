<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { NAV_ITEMS } from '@/router/navigation'
import { useUiStore } from '@/stores/ui'
import { useWorkspaceStore } from '@/stores/workspace'
import { matches } from '@/domain/metrics'
import { ArrowRight } from './icon-registry'

const ui = useUiStore()
const workspace = useWorkspaceStore()
const router = useRouter()

const results = computed(() => {
  const query = ui.paletteQuery
  const pages = NAV_ITEMS.filter((item) => matches(query, item.label, item.description)).map((item) => ({
    id: `page-${item.name}`,
    label: item.label,
    hint: item.description,
    icon: item.icon,
    go: () => router.push(item.path),
  }))

  const notes = workspace.data.notes
    .filter((note) => matches(query, note.title, note.body))
    .slice(0, 5)
    .map((note) => ({
      id: `note-${note.id}`,
      label: note.title || 'Bez tytułu',
      hint: 'Notatka',
      icon: NAV_ITEMS[1]?.icon,
      go: () => router.push('/notatki'),
    }))

  const contacts = workspace.data.contacts
    .filter((contact) => matches(query, contact.name, contact.email, contact.organization))
    .slice(0, 4)
    .map((contact) => ({
      id: `contact-${contact.id}`,
      label: contact.name,
      hint: contact.organization || 'Kontakt',
      icon: NAV_ITEMS[6]?.icon,
      go: () => router.push('/kontakty'),
    }))

  const tasks = workspace.data.tasks
    .filter((task) => matches(query, task.title, task.description))
    .slice(0, 4)
    .map((task) => ({
      id: `task-${task.id}`,
      label: task.title,
      hint: 'Zadanie',
      icon: NAV_ITEMS[5]?.icon,
      go: () => router.push('/zadania'),
    }))

  return [...pages, ...notes, ...contacts, ...tasks]
})

const close = () => {
  ui.commandOpen = false
  ui.paletteQuery = ''
}

const select = (index: number) => {
  results.value[index]?.go()
  close()
}

const onKeydown = (event: KeyboardEvent) => {
  if (event.key === 'Escape') close()
  if (event.key === 'Enter') select(0)
}
</script>

<template>
  <Teleport to="body">
    <div
      v-if="ui.commandOpen"
      class="fixed inset-0 z-70 flex items-start justify-center bg-black/60 p-4 pt-[12vh] backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-label="Szybkie wyszukiwanie"
      @click.self="close"
      @keydown="onKeydown"
    >
      <div class="w-full max-w-lg overflow-hidden rounded-md border border-[var(--app-line-strong)] bg-[var(--app-surface)]">
        <input
          v-model="ui.paletteQuery"
          class="h-11 w-full border-b border-[var(--app-line)] bg-transparent px-4 text-[13px] outline-none"
          placeholder="Przejdź do strony, notatki, kontaktu…"
          aria-label="Szukaj"
          autofocus
        />
        <ul class="max-h-80 overflow-y-auto py-1">
          <li v-for="(result, index) in results" :key="result.id">
            <button
              type="button"
              class="flex w-full items-center gap-2.5 px-3 py-2 text-left text-[12.5px] hover:bg-[var(--app-raised)]"
              @click="select(index)"
            >
              <component :is="result.icon" :size="13" class="text-[var(--app-muted)]" />
              <span class="flex-1 truncate text-[var(--app-ink)]">{{ result.label }}</span>
              <span class="truncate text-[11px] text-[var(--app-muted)]">{{ result.hint }}</span>
              <ArrowRight :size="12" class="text-[var(--app-muted)]" />
            </button>
          </li>
          <li v-if="!results.length" class="px-4 py-6 text-center text-[12px] text-[var(--app-muted)]">
            Brak wyników dla „{{ ui.paletteQuery }}”.
          </li>
        </ul>
        <footer class="flex items-center justify-between border-t border-[var(--app-line)] px-3 py-1.5 text-[10.5px] text-[var(--app-muted)]">
          <span>Enter — otwórz pierwszy wynik</span>
          <span>Esc — zamknij</span>
        </footer>
      </div>
    </div>
  </Teleport>
</template>
