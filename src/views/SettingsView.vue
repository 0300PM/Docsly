<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppField from '@/components/ui/AppField.vue'
import AppPanel from '@/components/ui/AppPanel.vue'
import PageHeader from '@/components/ui/PageHeader.vue'
import Badge from '@/components/ui/Badge.vue'
import { Refresh } from '@/components/ui/icon-registry'
import { API_URL, TOKEN_KEY } from '@/domain/collections'
import type { ThemeMode, ViewMode } from '@/domain/models'
import { readSession, writeSession } from '@/lib/storage'
import { useSettingsStore } from '@/stores/settings'
import { useUiStore } from '@/stores/ui'
import { useWorkspaceStore } from '@/stores/workspace'

const settings = useSettingsStore()
const workspace = useWorkspaceStore()
const ui = useUiStore()

const name = ref(workspace.workspace.name)
const apiBaseUrl = ref(settings.settings.apiBaseUrl)
const token = ref(readSession(TOKEN_KEY))
const health = ref<'idle' | 'ok' | 'error'>('idle')

watch(
  () => workspace.workspace.name,
  (value) => {
    name.value = value
  },
)

const themes: { id: ThemeMode; label: string }[] = [
  { id: 'dark', label: 'Ciemny' },
  { id: 'light', label: 'Jasny' },
  { id: 'system', label: 'Systemowy' },
]

const modes: { id: ViewMode; label: string; hint: string }[] = [
  { id: 'workspace', label: 'Lokalnie', hint: 'Dane w localStorage, bez sieci' },
  { id: 'public', label: 'FastAPI', hint: 'SQLite przez lokalny backend FastAPI' },
]

const stats = computed(() => [
  { label: 'Notatki', value: workspace.data.notes.length },
  { label: 'Dokumenty', value: workspace.data.documents.length },
  { label: 'Zadania', value: workspace.data.tasks.length },
  { label: 'Kontakty', value: workspace.data.contacts.length },
  { label: 'Transakcje', value: workspace.data.transactions.length },
  { label: 'Wpisy sejfu', value: workspace.data.vault.length },
])

const saveWorkspace = () => {
  workspace.renameWorkspace(name.value.trim() || 'Moja przestrzeń')
  ui.notify('Zapisano ustawienia przestrzeni', 'success')
}

const saveConnection = () => {
  const baseUrl = apiBaseUrl.value.trim().replace(/\/+$/, '') || API_URL
  settings.patch({ apiBaseUrl: baseUrl, gatewayUrl: baseUrl })
  writeSession(TOKEN_KEY, token.value.trim())
  ui.notify('Zapisano konfigurację połączenia', 'success')
}

const switchMode = async (mode: ViewMode) => {
  settings.patch({ viewMode: mode })
  await workspace.hydrate()
}

const checkHealth = async () => {
  health.value = 'idle'
  try {
    const response = await fetch(`${apiBaseUrl.value.replace(/\/+$/, '')}/api/health/`, {
      signal: AbortSignal.timeout(4000),
    })
    health.value = response.ok ? 'ok' : 'error'
  } catch {
    health.value = 'error'
  }
}
</script>

<template>
  <div class="mx-auto flex w-full max-w-4xl flex-col gap-3 p-3 sm:p-4">
    <PageHeader
      title="Ustawienia"
      breadcrumb="System"
      description="Wygląd, region, źródło danych i asystent."
    />
    <AppPanel title="Przestrzeń" description="Nazwa widoczna w nawigacji">
      <div class="flex flex-wrap items-end gap-2">
        <div class="min-w-[220px] flex-1">
          <AppField v-model="name" label="Nazwa" autocomplete="organization" />
        </div>
        <AppButton variant="primary" @click="saveWorkspace">Zapisz</AppButton>
      </div>
      <dl class="mt-3 grid grid-cols-3 gap-2 border-t border-[var(--app-line)] pt-3 sm:grid-cols-6">
        <div v-for="stat in stats" :key="stat.label">
          <dt class="text-[11px] text-[var(--app-muted)]">{{ stat.label }}</dt>
          <dd class="mono text-[13px]">{{ stat.value }}</dd>
        </div>
      </dl>
    </AppPanel>

    <AppPanel title="Wygląd" description="Motyw i język">
      <div class="flex flex-col gap-3">
        <div role="group" aria-labelledby="theme-label">
          <span id="theme-label" class="label">Motyw</span>
          <div class="flex gap-1.5">
            <button
              v-for="theme in themes"
              :key="theme.id"
              type="button"
              class="focus-ring rounded-sm border px-2.5 py-1.5 text-[12.5px]"
              :class="
                settings.settings.theme === theme.id
                  ? 'border-[var(--color-accent)] text-[var(--color-accent)]'
                  : 'border-[var(--app-line-strong)] text-[var(--app-dim)]'
              "
              :aria-pressed="settings.settings.theme === theme.id"
              @click="settings.setTheme(theme.id)"
            >
              {{ theme.label }}
            </button>
          </div>
        </div>
        <div role="group" aria-labelledby="locale-label">
          <span id="locale-label" class="label">Język i waluta</span>
          <div class="flex gap-1.5">
            <button
              v-for="locale in ['pl', 'en'] as const"
              :key="locale"
              type="button"
              class="focus-ring rounded-sm border px-2.5 py-1.5 text-[12.5px] uppercase"
              :class="
                settings.settings.locale === locale
                  ? 'border-[var(--color-accent)] text-[var(--color-accent)]'
                  : 'border-[var(--app-line-strong)] text-[var(--app-dim)]'
              "
              :aria-pressed="settings.settings.locale === locale"
              :aria-label="locale === 'pl' ? 'Język polski' : 'Język angielski'"
              @click="settings.patch({ locale })"
            >
              {{ locale }}
            </button>
            <label class="sr-only" for="settings-currency">Waluta</label>
            <select
              id="settings-currency"
              class="field h-8 w-24"
              :value="settings.settings.currency"
              @change="settings.patch({ currency: ($event.target as HTMLSelectElement).value })"
            >
              <option value="PLN">PLN</option>
              <option value="EUR">EUR</option>
              <option value="USD">USD</option>
              <option value="GBP">GBP</option>
            </select>
          </div>
        </div>
        <label class="flex items-center gap-2 text-[12.5px] text-[var(--app-dim)]">
          <input
            type="checkbox"
            :checked="settings.settings.reducedMotion"
            class="h-4 w-4 accent-[var(--color-accent)]"
            @change="settings.patch({ reducedMotion: ($event.target as HTMLInputElement).checked })"
          />
          Ogranicz animacje
        </label>
      </div>
    </AppPanel>

    <AppPanel title="Źródło danych" description="Lokalnie lub przez backend FastAPI">
      <div class="flex flex-col gap-3">
        <div class="grid gap-1.5 sm:grid-cols-2">
          <button
            v-for="mode in modes"
            :key="mode.id"
            type="button"
            class="focus-ring rounded-sm border px-3 py-2 text-left"
            :class="
              settings.settings.viewMode === mode.id
                ? 'border-[var(--color-accent)]'
                : 'border-[var(--app-line-strong)] hover:border-[var(--app-muted)]'
            "
            :aria-pressed="settings.settings.viewMode === mode.id"
            @click="switchMode(mode.id)"
          >
            <span class="block text-[12.5px]">{{ mode.label }}</span>
            <span class="block text-[11.5px] text-[var(--app-muted)]">{{ mode.hint }}</span>
          </button>
        </div>

        <div class="grid gap-3 sm:grid-cols-2">
          <AppField
            v-model="apiBaseUrl"
            label="Adres API"
            type="url"
            placeholder="http://127.0.0.1:8000"
            inputmode="url"
            hint="Domyślnie lokalny backend FastAPI na porcie 8000."
          />
          <AppField
            v-model="token"
            label="Token JWT"
            type="password"
            hint="Pusty pole = ponowne logowanie kontem dev."
            autocomplete="off"
          />
        </div>

        <div class="flex flex-wrap items-center gap-2">
          <AppButton variant="primary" @click="saveConnection">Zapisz</AppButton>
          <AppButton :icon="Refresh" @click="checkHealth">Sprawdź połączenie</AppButton>
          <Badge v-if="health === 'ok'" label="API odpowiada" tone="accent" />
          <Badge v-else-if="health === 'error'" label="Brak odpowiedzi" tone="danger" />
          <p
            v-if="workspace.lastSyncError"
            class="text-[11.5px] text-[var(--color-danger)]"
            role="alert"
          >
            {{ workspace.lastSyncError.slice(0, 120) }}
          </p>
        </div>
      </div>
    </AppPanel>
  </div>
</template>
