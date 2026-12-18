<script setup lang="ts">
import { computed, ref } from 'vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppField from '@/components/ui/AppField.vue'
import AppModal from '@/components/ui/AppModal.vue'
import Badge from '@/components/ui/Badge.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import PageHeader from '@/components/ui/PageHeader.vue'
import SearchField from '@/components/ui/SearchField.vue'
import { Copy, KeyRound, Plus, Trash } from '@/components/ui/icon-registry'
import { matches, passwordStrength, relativeTime } from '@/domain/metrics'
import type { VaultEntry } from '@/domain/models'
import { useSettingsStore } from '@/stores/settings'
import { useUiStore } from '@/stores/ui'
import { useWorkspaceStore } from '@/stores/workspace'

const workspace = useWorkspaceStore()
const settings = useSettingsStore()
const ui = useUiStore()

const query = ref('')
const creating = ref(false)
const revealed = ref<Set<string>>(new Set())
const form = ref({ service: '', login: '', secret: '', notes: '' })

const entries = computed(() =>
  workspace.data.vault
    .filter((entry) => matches(query.value, entry.service, entry.login, entry.notes))
    .sort((a, b) => a.service.localeCompare(b.service)),
)

const weak = computed(
  () => workspace.data.vault.filter((entry) => passwordStrength(entry.secret) === 'weak').length,
)

const createEntry = () => {
  const service = form.value.service.trim()
  if (!service) return
  workspace.add('vault', {
    service,
    login: form.value.login.trim(),
    secret: form.value.secret,
    notes: form.value.notes.trim(),
  } as unknown as Omit<VaultEntry, 'id' | 'createdAt' | 'updatedAt'>)
  workspace.log('note', 'Dodano wpis do sejfu', service)
  creating.value = false
  form.value = { service: '', login: '', secret: '', notes: '' }
}

const toggleReveal = (id: string) => {
  const next = new Set(revealed.value)
  if (next.has(id)) next.delete(id)
  else next.add(id)
  revealed.value = next
}

const copy = async (value: string) => {
  await navigator.clipboard.writeText(value)
  ui.notify('Skopiowano do schowka', 'success')
}

const strengthTone = (value: string) => {
  const level = passwordStrength(value)
  return level === 'strong' ? 'accent' : level === 'medium' ? 'neutral' : 'danger'
}

const strengthLabel = (value: string) => {
  const level = passwordStrength(value)
  return level === 'strong' ? 'Silne' : level === 'medium' ? 'Średnie' : 'Słabe'
}
</script>

<template>
  <div class="flex w-full flex-col gap-3 p-3 sm:p-4">
    <PageHeader
      title="Sejf"
      breadcrumb="Dane"
      description="Dane dostępowe zaszyfrowane po stronie serwera (ChaCha20-Poly1305)."
    />
    <div class="flex flex-wrap items-center gap-2">
      <SearchField v-model="query" placeholder="Szukaj w sejfie…" class="w-full max-w-xs" />
      <Badge v-if="weak" :label="`${weak} słabych haseł`" tone="danger" class="ml-auto" />
      <AppButton variant="primary" size="sm" :icon="Plus" @click="creating = true">Wpis</AppButton>
    </div>

    <p
      class="rounded-md border border-[var(--app-line)] bg-[var(--app-surface)] px-3 py-2 text-[12px] text-[var(--app-muted)]"
    >
      Wpisów zapisanych lokalnie:
      <span class="mono text-[var(--app-dim)]">{{ workspace.data.vault.length }}</span
      >. W trybie API dane są szyfrowane po stronie backendu — klucz nie opuszcza serwera.
    </p>

    <ul v-if="entries.length" class="flex flex-col gap-1.5">
      <li
        v-for="entry in entries"
        :key="entry.id"
        class="group flex flex-wrap items-center gap-2 rounded-md border border-[var(--app-line)] bg-[var(--app-surface)] px-3 py-2"
      >
        <KeyRound :size="13" class="shrink-0 text-[var(--app-muted)]" aria-hidden="true" />
        <div class="min-w-0 flex-1">
          <p class="truncate text-[12.5px] font-medium">{{ entry.service }}</p>
          <p class="truncate text-[11px] text-[var(--app-muted)]">
            {{ entry.login || 'Brak loginu' }}
          </p>
        </div>
        <code
          class="mono max-w-[180px] truncate rounded-xs border border-[var(--app-line)] px-1.5 py-0.5 text-[11.5px] text-[var(--app-dim)]"
        >
          <span class="sr-only">{{ revealed.has(entry.id) ? 'Hasło' : 'Hasło ukryte' }}:</span>
          {{ revealed.has(entry.id) ? entry.secret : '••••••••••' }}
        </code>
        <Badge :label="strengthLabel(entry.secret)" :tone="strengthTone(entry.secret)" />
        <div class="flex items-center gap-0.5">
          <AppButton
            size="sm"
            variant="ghost"
            :aria-pressed="revealed.has(entry.id)"
            :aria-label="`${revealed.has(entry.id) ? 'Ukryj' : 'Pokaż'} hasło ${entry.service}`"
            @click="toggleReveal(entry.id)"
          >
            {{ revealed.has(entry.id) ? 'Ukryj' : 'Pokaż' }}
          </AppButton>
          <AppButton
            size="sm"
            variant="ghost"
            :icon="Copy"
            :aria-label="`Kopiuj hasło ${entry.service}`"
            @click="copy(entry.secret)"
          />
          <AppButton
            size="sm"
            variant="ghost"
            :icon="Trash"
            :aria-label="`Usuń wpis ${entry.service}`"
            @click="workspace.remove('vault', entry.id)"
          />
        </div>
        <span class="mono w-full text-[11px] text-[var(--app-muted)]">
          Aktualizacja: {{ relativeTime(entry.updatedAt, settings.settings.locale) }}
        </span>
      </li>
    </ul>

    <div v-else class="rounded-md border border-[var(--app-line)] bg-[var(--app-surface)]">
      <EmptyState
        title="Sejf jest pusty"
        description="Przechowuj dane dostępowe do środowisk, hostingu i integracji."
        :icon="KeyRound"
        action-label="Dodaj wpis"
        @action="creating = true"
      />
    </div>

    <AppModal
      :open="creating"
      title="Nowy wpis w sejfie"
      description="Dane dostępowe"
      @close="creating = false"
    >
      <form class="flex flex-col gap-3" @submit.prevent="createEntry">
        <AppField
          v-model="form.service"
          label="Usługa"
          placeholder="np. Hosting produkcyjny"
          required
        />
        <AppField v-model="form.login" label="Login" placeholder="deploy@docsly.app" />
        <AppField v-model="form.secret" label="Hasło / token" type="password" />
        <AppField v-model="form.notes" label="Notatki" :rows="2" />
        <div class="flex justify-end gap-2 pt-1">
          <AppButton @click="creating = false">Anuluj</AppButton>
          <AppButton variant="primary" type="submit">Zapisz</AppButton>
        </div>
      </form>
    </AppModal>
  </div>
</template>
