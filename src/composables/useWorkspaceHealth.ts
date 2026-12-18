import { computed } from 'vue'
import { useSettingsStore } from '@/stores/settings'
import { useWorkspaceStore } from '@/stores/workspace'

export type HealthTone = 'ok' | 'warn' | 'down'

export interface HealthItem {
  id: string
  label: string
  value: string
  tone: HealthTone
}

export const useWorkspaceHealth = () => {
  const workspace = useWorkspaceStore()
  const settings = useSettingsStore()

  const items = computed<HealthItem[]>(() => {
    const mode = workspace.repository.mode
    const pending = workspace.pendingCount
    return [
      {
        id: 'source',
        label: 'Źródło danych',
        value: mode === 'api' ? 'API · Rust' : 'Lokalne',
        tone: mode === 'api' ? 'ok' : 'warn',
      },
      {
        id: 'sync',
        label: 'Synchronizacja',
        value: pending ? `${pending} w toku` : 'Aktualna',
        tone: pending ? 'warn' : 'ok',
      },
      { id: 'space', label: 'Przestrzeń', value: workspace.workspace.name, tone: 'ok' },
      { id: 'locale', label: 'Region', value: settings.settings.locale.toUpperCase(), tone: 'ok' },
    ]
  })

  return { items }
}
