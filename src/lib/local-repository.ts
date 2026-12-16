import { ASSISTANT_MODEL, COLLECTIONS } from '@/domain/collections'
import { emptyData, id, now } from '@/domain/models'
import type { CollectionKey, Workspace, WorkspaceData } from '@/domain/models'
import type { Repository } from './repository'
import { createDebouncer, readStored, removeStored, writeStored } from './storage'

const DATA_KEY = 'docsly.data'
const WORKSPACE_KEY = 'docsly.workspace'

const DEMO_ANSWER = (prompt: string): string =>
  [
    'Tryb lokalny nie wysyła zapytań do modelu.',
    `Zapisane zapytanie: „${prompt.slice(0, 160)}”.`,
    'Aby uzyskać odpowiedź z modelu, ustaw tryb API i uruchom backend FastAPI.',
  ].join('\n\n')

const createWorkspace = (): Workspace => ({
  id: id(),
  name: 'Moja przestrzeń',
  slug: 'moja-przestrzen',
  plan: 'free',
  createdAt: now(),
})

const normaliseData = (stored: Partial<WorkspaceData> | null): WorkspaceData => {
  const data = emptyData()
  if (!stored) return data
  for (const key of COLLECTIONS) {
    const value = stored[key]
    if (Array.isArray(value)) (data[key] as unknown[]) = value
  }
  return data
}

const localScript = (
  language: string,
  source: string,
): { output: string; failed: boolean; durationMs: number } => {
  const started = performance.now()
  const lines = source.split('\n').length
  const echo =
    language === 'javascript' || language === 'typescript'
      ? 'Tryb lokalny wykonuje wyłącznie skrypt w Web Workerze.'
      : 'Uruchamianie poza przeglądarką wymaga backendu FastAPI.'
  return {
    output: `${echo}\nPlik: ${lines} linii, ${source.length} znaków.\n\n${source.slice(0, 400)}`,
    failed: false,
    durationMs: Math.round(performance.now() - started),
  }
}

const wait = (ms: number) => new Promise((resolve) => setTimeout(resolve, ms))

export const createLocalRepository = (): Repository => {
  let data = normaliseData(readStored<Partial<WorkspaceData> | null>(DATA_KEY, null))
  const workspace = readStored<Workspace | null>(WORKSPACE_KEY, null) ?? createWorkspace()
  writeStored(WORKSPACE_KEY, workspace)

  const writes = createDebouncer(240)
  const persist = () => writeStored(DATA_KEY, data)

  return {
    mode: 'local',

    async loadWorkspace() {
      return workspace
    },

    async loadData() {
      return data
    },

    async loadAssistantStatus() {
      return { provider: 'local', model: ASSISTANT_MODEL, configured: false }
    },

    async save(collection: CollectionKey, items: unknown[]) {
      data = { ...data, [collection]: items } as WorkspaceData
      writes.schedule(collection, persist)
    },

    async *streamChat(_threadId: string, prompt: string, signal: AbortSignal) {
      const answer = DEMO_ANSWER(prompt)
      for (const word of answer.split(' ')) {
        if (signal.aborted) return
        await wait(18)
        yield `${word} `
      }
    },

    async runCode(language: string, source: string) {
      return localScript(language, source)
    },

    flush() {
      writes.flush('all', persist)
    },
  }
}

export const saveLocalWorkspace = (workspace: Workspace): void => {
  writeStored(WORKSPACE_KEY, workspace)
}

export const clearLocalData = (): void => {
  removeStored(DATA_KEY)
  removeStored(WORKSPACE_KEY)
}
