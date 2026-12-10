<script setup lang="ts">
import { computed, ref } from 'vue'
import AppButton from '@/components/ui/AppButton.vue'
import Badge from '@/components/ui/Badge.vue'
import { Clock, Play, Trash } from '@/components/ui/icon-registry'
import { RUNNABLE_LANGUAGES, languageById } from '@/domain/labels'
import type { RunnableLanguageId } from '@/domain/labels'
import { relativeTime } from '@/domain/metrics'
import { useSettingsStore } from '@/stores/settings'
import { useUiStore } from '@/stores/ui'
import { useWorkspaceStore } from '@/stores/workspace'

const workspace = useWorkspaceStore()
const settings = useSettingsStore()
const ui = useUiStore()

const language = ref<RunnableLanguageId>('python')
const source = ref(
  ['def main() -> None:', '    items = [3, 1, 2]', '    print(sorted(items))', '', '', 'main()'].join('\n'),
)
const running = ref(false)
const output = ref('')
const failed = ref(false)
const duration = ref(0)
const history = computed(() => workspace.data.snippets.slice(0, 8))

const run = async () => {
  if (running.value) return
  running.value = true
  failed.value = false
  try {
    const snippet = await workspace.runSnippet(language.value, source.value)
    output.value = snippet.output
    failed.value = snippet.failed
    duration.value = snippet.durationMs
  } catch (error) {
    failed.value = true
    output.value = error instanceof Error ? error.message : String(error)
    ui.notify('Uruchomienie nie powiodło się', 'error')
  } finally {
    running.value = false
  }
}

const restore = (id: string) => {
  const snippet = workspace.data.snippets.find((item) => item.id === id)
  if (!snippet) return
  source.value = snippet.source
  language.value = snippet.language as RunnableLanguageId
  output.value = snippet.output
  duration.value = snippet.durationMs
}

const clearHistory = () => {
  workspace.replace('snippets', [])
}

const onTab = (event: KeyboardEvent) => {
  if (event.key !== 'Tab') return
  event.preventDefault()
  const target = event.target as HTMLTextAreaElement
  const start = target.selectionStart
  source.value = `${source.value.slice(0, start)}  ${source.value.slice(target.selectionEnd)}`
  requestAnimationFrame(() => {
    target.selectionStart = target.selectionEnd = start + 2
  })
}
</script>

<template>
  <div class="grid h-[calc(100dvh-3rem)] min-h-0 gap-0 lg:grid-cols-[1fr_320px]">
    <section class="flex min-h-0 min-w-0 flex-col border-r border-[var(--app-line)]">
      <div class="flex flex-wrap items-center gap-2 border-b border-[var(--app-line)] p-2">
        <select
          v-model="language"
          class="field h-8 w-40"
          aria-label="Język programowania"
        >
          <option v-for="item in RUNNABLE_LANGUAGES" :key="item.id" :value="item.id">
            {{ item.label }} {{ item.version }}
          </option>
        </select>
        <Badge :label="languageById(language).filename" />
        <div class="ml-auto flex items-center gap-1.5">
          <AppButton size="sm" variant="primary" :icon="Play" :disabled="running" @click="run">
            {{ running ? 'Uruchamianie…' : 'Uruchom' }}
          </AppButton>
          <kbd class="mono hidden rounded-xs border border-[var(--app-line-strong)] px-1 text-[10px] text-[var(--app-muted)] sm:block">Ctrl Enter</kbd>
        </div>
      </div>

      <textarea
        v-model="source"
        class="min-h-0 flex-1 resize-none border-0 bg-[var(--app-bg)] p-3 font-mono text-[12.5px] leading-relaxed outline-none"
        spellcheck="false"
        aria-label="Kod źródłowy"
        @keydown.tab="onTab"
        @keydown.ctrl.enter="run"
        @keydown.meta.enter="run"
      />

      <div class="flex h-56 min-h-0 flex-col border-t border-[var(--app-line)]">
        <div class="flex items-center gap-2 border-b border-[var(--app-line)] px-2 py-1">
          <span class="text-[11px] font-medium text-[var(--app-dim)]">Wyjście</span>
          <Badge v-if="failed" label="Błąd" tone="danger" />
          <span v-else-if="duration" class="mono text-[10.5px] text-[var(--app-muted)]">{{ duration }} ms</span>
        </div>
        <pre class="min-h-0 flex-1 overflow-auto p-3 font-mono text-[12px] leading-relaxed text-[var(--app-dim)]">{{ output || 'Uruchom kod, aby zobaczyć wynik.' }}</pre>
      </div>
    </section>

    <aside class="hidden min-h-0 flex-col overflow-y-auto lg:flex">
      <div class="flex items-center justify-between border-b border-[var(--app-line)] px-3 py-2">
        <span class="text-[11px] tracking-[0.08em] text-[var(--app-muted)] uppercase">Historia</span>
        <button type="button" class="focus-ring text-[11px] text-[var(--app-muted)] hover:text-[var(--color-danger)]" @click="clearHistory">
          Wyczyść
        </button>
      </div>
      <ul class="p-1.5">
        <li v-for="snippet in history" :key="snippet.id" class="group flex items-start gap-1">
          <button
            type="button"
            class="focus-ring min-w-0 flex-1 rounded-sm px-2 py-1.5 text-left hover:bg-[var(--app-surface)]"
            @click="restore(snippet.id)"
          >
            <span class="block truncate text-[12px]">{{ snippet.title }}</span>
            <span class="flex items-center gap-1.5 text-[10px] text-[var(--app-muted)]">
              <Clock :size="9" />
              {{ relativeTime(snippet.createdAt, settings.settings.locale) }}
              <span class="mono">{{ snippet.durationMs }} ms</span>
            </span>
          </button>
          <button
            type="button"
            class="focus-ring mt-1 grid h-5 w-5 place-items-center rounded-sm text-[var(--app-muted)] opacity-0 group-hover:opacity-100 hover:text-[var(--color-danger)]"
            aria-label="Usuń wpis historii"
            @click="workspace.remove('snippets', snippet.id)"
          >
            <Trash :size="11" />
          </button>
        </li>
        <li v-if="!history.length" class="px-2 py-6 text-center text-[11.5px] text-[var(--app-muted)]">
          Brak uruchomień. Historia zapisuje kod i wynik.
        </li>
      </ul>
    </aside>
  </div>
</template>
