<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppField from '@/components/ui/AppField.vue'
import AppPanel from '@/components/ui/AppPanel.vue'
import Badge from '@/components/ui/Badge.vue'
import { Refresh } from '@/components/ui/icon-registry'
import type { ThemeMode, ViewMode } from '@/domain/models'
import { useSettingsStore } from '@/stores/settings'
import { useUiStore } from '@/stores/ui'
import { useWorkspaceStore } from '@/stores/workspace'

const settings = useSettingsStore()
const workspace = useWorkspaceStore()
const ui = useUiStore()

const name = ref(workspace.workspace.name)
const apiBaseUrl = ref(settings.settings.apiBaseUrl)
const gatewayUrl = ref(settings.settings.gatewayUrl)
const token = ref(sessionStorage.getItem('docsly.token') ?? '')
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
  { id: 'public', label: 'API', hint: 'Django + Redis przez gateway' },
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
  settings.patch({ apiBaseUrl: apiBaseUrl.value.trim(), gatewayUrl: gatewayUrl.value.trim() })
  if (token.value) sessionStorage.setItem('docsly.token', token.value)
  else sessionStorage.removeItem('docsly.token')
  ui.notify('Zapisano konfigurację połączenia', 'success')
}

const switchMode = async (mode: ViewMode) => {
  settings.patch({ viewMode: mode })
  await workspace.hydrate()
}

const checkHealth = async () => {
  health.value = 'idle'
  try {
    const response = await fetch(`${gatewayUrl.value.replace(/\/$/, '')}/health`, {
      signal: AbortSignal.timeout(4000),
    })
    health.value = response.ok ? 'ok' : 'error'
  } catch {
    health.value = 'error'
  }
}
</script>

<template>
  <div class="mx-auto flex w-full max-w-3xl flex-col gap-3 p-3 sm:p-4">
    <AppPanel title="Przestrzeń" description="Nazwa widoczna w nawigacji">
      <div class="flex flex-wrap items-end gap-2">
        <div class="min-w-[220px] flex-1">
          <AppField v-model="name" label="Nazwa" />
        </div>
        <AppButton variant="primary" @click="saveWorkspace">Zapisz</AppButton>
      </div>
      <dl class="mt-3 grid grid-cols-3 gap-2 border-t border-[var(--app-line)] pt-3 sm:grid-cols-6">
        <div v-for="stat in stats" :key="stat.label">
          <dt class="text-[10px] text-[var(--app-muted)]">{{ stat.label }}</dt>
          <dd class="mono text-[13px]">{{ stat.value }}</dd>
        </div>
      </dl>
    </AppPanel>

    <AppPanel title="Wygląd" description="Motyw i język">
      <div class="flex flex-col gap-3">
        <div>
          <span class="label">Motyw</span>
          <div class="flex gap-1.5">
            <button
              v-for="theme in themes"
              :key="theme.id"
              type="button"
              class="focus-ring rounded-sm border px-2.5 py-1 text-[12px]"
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
        <div>
          <span class="label">Język i waluta</span>
          <div class="flex gap-1.5">
            <button
              v-for="locale in ['pl', 'en'] as const"
              :key="locale"
              type="button"
              class="focus-ring rounded-sm border px-2.5 py-1 text-[12px] uppercase"
              :class="
                settings.settings.locale === locale
                  ? 'border-[var(--color-accent)] text-[var(--color-accent)]'
                  : 'border-[var(--app-line-strong)] text-[var(--app-dim)]'
              "
              @click="settings.patch({ locale })"
            >
              {{ locale }}
            </button>
            <select class="field h-7 w-24" :value="settings.settings.currency" aria-label="Waluta" @change="settings.patch({ currency: ($event.target as HTMLSelectElement).value })">
              <option value="PLN">PLN</option>
              <option value="EUR">EUR</option>
              <option value="USD">USD</option>
              <option value="GBP">GBP</option>
            </select>
          </div>
        </div>
        <label class="flex items-center gap-2 text-[12px] text-[var(--app-dim)]">
          <input
            type="checkbox"
            :checked="settings.settings.reducedMotion"
            class="h-3.5 w-3.5 accent-[var(--color-accent)]"
            @change="settings.patch({ reducedMotion: ($event.target as HTMLInputElement).checked })"
          />
          Ogranicz animacje
        </label>
      </div>
    </AppPanel>

    <AppPanel title="Źródło danych" description="Lokalnie lub przez backend Django">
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
            <span class="block text-[11px] text-[var(--app-muted)]">{{ mode.hint }}</span>
          </button>
        </div>

        <div class="grid gap-3 sm:grid-cols-2">
          <AppField v-model="apiBaseUrl" label="Adres API" type="url" placeholder="http://localhost:8000" />
          <AppField v-model="gatewayUrl" label="Adres gateway" type="url" placeholder="http://localhost:8080" />
        </div>
        <AppField v-model="token" label="Token JWT" type="password" hint="Pobierz z /api/auth/token/" />

        <div class="flex flex-wrap items-center gap-2">
          <AppButton variant="primary" @click="saveConnection">Zapisz</AppButton>
          <AppButton :icon="Refresh" @click="checkHealth">Sprawdź gateway</AppButton>
          <Badge v-if="health === 'ok'" label="Gateway odpowiada" tone="accent" />
          <Badge v-else-if="health === 'error'" label="Brak odpowiedzi" tone="danger" />
          <Badge v-if="workspace.lastSyncError" :label="workspace.lastSyncError.slice(0, 60)" tone="danger" />
        </div>
      </div>
    </AppPanel>
  </div>
</template>
