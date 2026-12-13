<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { NAV_ITEMS } from '@/router/navigation'
import { useUiStore } from '@/stores/ui'
import { useWorkspaceStore } from '@/stores/workspace'
import { matches } from '@/domain/metrics'
import { activeElement, restoreFocus, trapTab } from '@/lib/a11y'
import { ArrowRight } from './icon-registry'

interface PaletteResult {
  id: string
  label: string
  hint: string
  icon: (typeof NAV_ITEMS)[number]['icon']
  go: () => void
}

const ui = useUiStore()
const workspace = useWorkspaceStore()
const router = useRouter()

const dialog = ref<HTMLElement | null>(null)
const input = ref<HTMLInputElement | null>(null)
const activeIndex = ref(0)
let previous: HTMLElement | null = null

const byName = (name: string) => NAV_ITEMS.find((item) => item.name === name)

const results = computed<PaletteResult[]>(() => {
  const query = ui.paletteQuery
  const pages = NAV_ITEMS.filter((item) => matches(query, item.label, item.description)).map(
    (item) => ({
      id: `page-${item.name}`,
      label: item.label,
      hint: item.description,
      icon: item.icon,
      go: () => void router.push(item.path),
    }),
  )

  const notes = workspace.data.notes
    .filter((note) => matches(query, note.title, note.body))
    .slice(0, 5)
    .map((note) => ({
      id: `note-${note.id}`,
      label: note.title || 'Bez tytułu',
      hint: 'Notatka',
      icon: byName('notes')!.icon,
      go: () => void router.push('/notatki'),
    }))

  const contacts = workspace.data.contacts
    .filter((contact) => matches(query, contact.name, contact.email, contact.organization))
    .slice(0, 4)
    .map((contact) => ({
      id: `contact-${contact.id}`,
      label: contact.name,
      hint: contact.organization || 'Kontakt',
      icon: byName('crm')!.icon,
      go: () => void router.push('/kontakty'),
    }))

  const tasks = workspace.data.tasks
    .filter((task) => matches(query, task.title, task.description))
    .slice(0, 4)
    .map((task) => ({
      id: `task-${task.id}`,
      label: task.title,
      hint: 'Zadanie',
      icon: byName('tasks')!.icon,
      go: () => void router.push('/zadania'),
    }))

  return [...pages, ...notes, ...contacts, ...tasks]
})

const close = () => {
  ui.closeCommand()
  activeIndex.value = 0
  restoreFocus(previous)
}

const select = (index: number) => {
  const result = results.value[index]
  if (!result) return
  result.go()
  close()
}

const move = (delta: number) => {
  const total = results.value.length
  if (!total) return
  activeIndex.value = (activeIndex.value + delta + total) % total
}

const onKeydown = (event: KeyboardEvent) => {
  if (event.key === 'Escape') {
    event.stopPropagation()
    close()
    return
  }
  if (event.key === 'ArrowDown') {
    event.preventDefault()
    move(1)
    return
  }
  if (event.key === 'ArrowUp') {
    event.preventDefault()
    move(-1)
    return
  }
  if (event.key === 'Enter') {
    event.preventDefault()
    select(activeIndex.value)
    return
  }
  trapTab(event, dialog.value)
}

watch(
  () => ui.paletteQuery,
  () => {
    activeIndex.value = 0
  },
)

watch(
  () => ui.commandOpen,
  (open) => {
    if (open) {
      previous = activeElement()
      activeIndex.value = 0
      requestAnimationFrame(() => input.value?.focus())
    }
  },
)

const optionId = (id: string) => `palette-${id}`
const activeDescendant = computed(() => {
  const result = results.value[activeIndex.value]
  return result ? optionId(result.id) : undefined
})
</script>

<template>
  <Teleport to="body">
    <div
      v-if="ui.commandOpen"
      class="fixed inset-0 z-70 flex items-start justify-center bg-black/60 p-4 pt-[12vh] backdrop-blur-sm"
      @click.self="close"
      @keydown="onKeydown"
    >
      <div
        ref="dialog"
        class="w-full max-w-lg overflow-hidden rounded-md border border-[var(--app-line-strong)] bg-[var(--app-surface)] shadow-[0_24px_80px_-24px_rgba(0,0,0,0.8)]"
        role="dialog"
        aria-modal="true"
        aria-labelledby="palette-title"
      >
        <h2 id="palette-title" class="sr-only">Szybkie wyszukiwanie</h2>
        <input
          ref="input"
          v-model="ui.paletteQuery"
          class="h-11 w-full border-b border-[var(--app-line)] bg-transparent px-4 text-[13px] outline-none"
          placeholder="Przejdź do strony, notatki, kontaktu…"
          aria-label="Szukaj"
          role="combobox"
          aria-expanded="true"
          aria-controls="palette-results"
          aria-autocomplete="list"
          :aria-activedescendant="activeDescendant"
          autocomplete="off"
          spellcheck="false"
        />
        <ul
          id="palette-results"
          class="max-h-80 overflow-y-auto py-1"
          role="listbox"
          aria-label="Wyniki wyszukiwania"
        >
          <li
            v-for="(result, index) in results"
            :id="optionId(result.id)"
            :key="result.id"
            role="option"
            :aria-selected="index === activeIndex"
            class="flex cursor-pointer items-center gap-2.5 px-3 py-2 text-[12.5px]"
            :class="index === activeIndex ? 'bg-[var(--app-raised)]' : ''"
            @click="select(index)"
            @mousemove="activeIndex = index"
          >
            <component
              :is="result.icon"
              :size="13"
              class="text-[var(--app-muted)]"
              aria-hidden="true"
            />
            <span class="flex-1 truncate text-[var(--app-ink)]">{{ result.label }}</span>
            <span class="truncate text-[11px] text-[var(--app-muted)]">{{ result.hint }}</span>
            <ArrowRight :size="12" class="text-[var(--app-muted)]" aria-hidden="true" />
          </li>
          <li
            v-if="!results.length"
            class="px-4 py-6 text-center text-[12px] text-[var(--app-muted)]"
          >
            Brak wyników dla „{{ ui.paletteQuery }}”.
          </li>
        </ul>
        <footer
          class="flex items-center justify-between border-t border-[var(--app-line)] px-3 py-1.5 text-[11px] text-[var(--app-muted)]"
        >
          <span>↑ ↓ — wybór, Enter — otwórz</span>
          <span>Esc — zamknij</span>
        </footer>
      </div>
    </div>
  </Teleport>
</template>
