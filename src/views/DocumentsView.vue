<script setup lang="ts">
import { computed, ref } from 'vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppField from '@/components/ui/AppField.vue'
import AppModal from '@/components/ui/AppModal.vue'
import AppPanel from '@/components/ui/AppPanel.vue'
import Badge from '@/components/ui/Badge.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import PageHeader from '@/components/ui/PageHeader.vue'
import SearchField from '@/components/ui/SearchField.vue'
import SegmentedTabs from '@/components/ui/SegmentedTabs.vue'
import { Copy, ExternalLink, FileText, Plus, Trash } from '@/components/ui/icon-registry'
import { DOCUMENT_KIND_LABEL } from '@/domain/labels'
import { bytes, formatDateTime, matches } from '@/domain/metrics'
import type { DocumentFile, DocumentKind } from '@/domain/models'
import { useSettingsStore } from '@/stores/settings'
import { useUiStore } from '@/stores/ui'
import { useWorkspaceStore } from '@/stores/workspace'

const workspace = useWorkspaceStore()
const settings = useSettingsStore()
const ui = useUiStore()

const query = ref('')
const kind = ref('all')
const selectedId = ref<string | null>(null)
const creating = ref(false)
const draftName = ref('')
const draftKind = ref<DocumentKind>('doc')
const draftFolder = ref('Dokumenty')

const tabs = computed(() => [
  { id: 'all', label: 'Wszystko', count: workspace.data.documents.length },
  ...(['doc', 'sheet', 'board', 'spec'] as DocumentKind[]).map((item) => ({
    id: String(item),
    label: DOCUMENT_KIND_LABEL[item] ?? item,
    count: workspace.data.documents.filter((document) => document.kind === item).length,
  })),
])

const filtered = computed(() =>
  workspace.data.documents
    .filter((document) => (kind.value === 'all' ? true : document.kind === kind.value))
    .filter((document) => matches(query.value, document.name, document.folder, document.content))
    .sort((a, b) => b.updatedAt.localeCompare(a.updatedAt)),
)

const selected = computed<DocumentFile | null>(
  () =>
    workspace.data.documents.find((document) => document.id === selectedId.value) ??
    filtered.value[0] ??
    null,
)

const createDocument = () => {
  const name = draftName.value.trim() || 'Bez nazwy'
  const content = ''
  const document = workspace.add('documents', {
    name,
    kind: draftKind.value,
    folder: draftFolder.value.trim() || 'Dokumenty',
    content,
    size: content.length,
    shared: false,
  } as unknown as Omit<DocumentFile, 'id' | 'createdAt' | 'updatedAt'>)
  workspace.log('note', 'Utworzono dokument', name)
  selectedId.value = document.id
  creating.value = false
  draftName.value = ''
  ui.notify(`Utworzono ${name}`, 'success')
}

const patchSelected = (patch: Partial<DocumentFile>) => {
  if (!selected.value) return
  const content = patch.content ?? selected.value.content
  workspace.update('documents', selected.value.id, { ...patch, size: content.length })
}

const removeSelected = () => {
  if (!selected.value) return
  workspace.remove('documents', selected.value.id)
  selectedId.value = null
  ui.notify('Dokument usunięty')
}

const copyLink = async () => {
  if (!selected.value) return
  const link = `${location.origin}/dokumenty?d=${selected.value.id}`
  await navigator.clipboard.writeText(link)
  ui.notify('Link skopiowany do schowka', 'success')
}
</script>

<template>
  <div class="flex h-[calc(100dvh-3rem)] min-h-0 flex-col">
    <div class="shrink-0 px-3 pt-3 sm:px-4">
      <PageHeader
        title="Dokumenty"
        breadcrumb="Praca"
        description="Dokumenty, arkusze, tablice i specyfikacje zespołu."
      />
    </div>
    <div class="flex min-h-0 flex-1">
      <section
        class="flex w-full max-w-[340px] shrink-0 flex-col border-r border-[var(--app-line)] md:w-[340px]"
      >
        <div class="flex flex-col gap-2 border-b border-[var(--app-line)] p-2.5">
          <div class="flex items-center gap-2">
            <SearchField v-model="query" placeholder="Szukaj dokumentów…" class="flex-1" />
            <AppButton
              variant="primary"
              size="sm"
              :icon="Plus"
              aria-label="Nowy dokument"
              @click="creating = true"
            />
          </div>
          <SegmentedTabs v-model="kind" :tabs="tabs" label="Typy dokumentów" />
        </div>

        <ul class="min-h-0 flex-1 overflow-y-auto" aria-label="Lista dokumentów">
          <li v-for="document in filtered" :key="document.id">
            <button
              type="button"
              :aria-current="selected?.id === document.id ? 'true' : undefined"
              class="focus-ring flex w-full flex-col gap-1 border-b border-[var(--app-line)] px-3 py-2 text-left"
              :class="
                selected?.id === document.id
                  ? 'bg-[var(--app-raised)]'
                  : 'hover:bg-[var(--app-surface)]'
              "
              @click="selectedId = document.id"
            >
              <span class="flex items-center gap-1.5">
                <FileText :size="12" class="shrink-0 text-[var(--app-muted)]" aria-hidden="true" />
                <span class="truncate text-[12.5px] font-medium">{{ document.name }}</span>
              </span>
              <span class="flex items-center gap-1.5">
                <Badge
                  :label="DOCUMENT_KIND_LABEL[document.kind] ?? document.kind"
                  :tone="document.shared ? 'accent' : 'neutral'"
                />
                <span class="mono text-[11px] text-[var(--app-muted)]">{{
                  bytes(document.size)
                }}</span>
                <span class="mono ml-auto text-[11px] text-[var(--app-muted)]">{{
                  formatDateTime(document.updatedAt, settings.settings.locale)
                }}</span>
              </span>
            </button>
          </li>
          <li v-if="!filtered.length">
            <EmptyState
              title="Brak dokumentów"
              description="Dokumenty, arkusze, tablice i specyfikacje w jednym miejscu."
              :icon="FileText"
              action-label="Nowy dokument"
              @action="creating = true"
            />
          </li>
        </ul>
      </section>

      <section class="min-w-0 flex-1 overflow-y-auto">
        <div v-if="selected" class="mx-auto flex w-full max-w-3xl flex-col gap-3 p-4">
          <div class="flex flex-wrap items-center gap-2">
            <label class="sr-only" for="document-name">Nazwa dokumentu</label>
            <input
              id="document-name"
              class="min-w-0 flex-1 border-0 bg-transparent text-[18px] font-semibold tracking-tight outline-none"
              :value="selected.name"
              @input="patchSelected({ name: ($event.target as HTMLInputElement).value })"
            />
            <AppButton
              size="sm"
              :icon="ExternalLink"
              :aria-pressed="selected.shared"
              @click="patchSelected({ shared: !selected.shared })"
            >
              {{ selected.shared ? 'Publiczny' : 'Prywatny' }}
            </AppButton>
            <AppButton size="sm" :icon="Copy" @click="copyLink">Link</AppButton>
            <AppButton
              size="sm"
              variant="ghost"
              :icon="Trash"
              aria-label="Usuń dokument"
              @click="removeSelected"
            />
          </div>

          <div class="flex flex-wrap items-center gap-3 text-[11.5px] text-[var(--app-muted)]">
            <span>Folder: {{ selected.folder }}</span>
            <span class="mono">{{ bytes(selected.size) }}</span>
            <span
              >Aktualizacja:
              {{ formatDateTime(selected.updatedAt, settings.settings.locale) }}</span
            >
          </div>

          <label class="sr-only" for="document-content">Treść dokumentu</label>
          <textarea
            id="document-content"
            class="min-h-[62vh] w-full resize-none rounded-md border border-[var(--app-line)] bg-[var(--app-surface)] p-3 font-mono text-[12.5px] leading-relaxed outline-none focus-visible:border-[var(--app-focus)]"
            :value="selected.content"
            :placeholder="
              selected.kind === 'sheet'
                ? 'a,b,c\n1,2,3'
                : selected.kind === 'board'
                  ? 'Backlog | W toku | Gotowe'
                  : 'Treść dokumentu…'
            "
            @input="patchSelected({ content: ($event.target as HTMLTextAreaElement).value })"
          />
        </div>

        <div v-else class="p-4">
          <AppPanel title="Dokumenty" description="Wybierz dokument lub utwórz nowy">
            <EmptyState
              title="Nic nie jest wybrane"
              description="Dokumenty wspierają udostępnianie linkiem i foldery."
              :icon="FileText"
              action-label="Nowy dokument"
              @action="creating = true"
            />
          </AppPanel>
        </div>
      </section>

      <AppModal
        :open="creating"
        title="Nowy dokument"
        description="Nazwa, typ i folder"
        @close="creating = false"
      >
        <form class="flex flex-col gap-3" @submit.prevent="createDocument">
          <AppField v-model="draftName" label="Nazwa" placeholder="np. Architektura API" required />
          <AppField v-model="draftFolder" label="Folder" placeholder="Dokumenty" />
          <div>
            <span class="label" id="document-kind-label">Typ</span>
            <div class="grid grid-cols-2 gap-1.5">
              <button
                v-for="item in ['doc', 'sheet', 'board', 'spec'] as DocumentKind[]"
                :key="item"
                type="button"
                class="focus-ring rounded-sm border px-2 py-2 text-[12.5px]"
                :class="
                  draftKind === item
                    ? 'border-[var(--color-accent)] text-[var(--color-accent)]'
                    : 'border-[var(--app-line-strong)] text-[var(--app-dim)]'
                "
                :aria-pressed="draftKind === item"
                @click="draftKind = item"
              >
                {{ DOCUMENT_KIND_LABEL[item] }}
              </button>
            </div>
          </div>
          <div class="flex justify-end gap-2 pt-1">
            <AppButton @click="creating = false">Anuluj</AppButton>
            <AppButton variant="primary" type="submit">Utwórz</AppButton>
          </div>
        </form>
      </AppModal>
    </div>
  </div>
</template>
