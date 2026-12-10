import { emptyData, id, now } from '@/domain/models'
import type { CollectionKey, Workspace, WorkspaceData } from '@/domain/models'
import type { Repository } from './repository'

const DATA_KEY = 'docsly.data'
const WORKSPACE_KEY = 'docsly.workspace'

const COLLECTIONS: CollectionKey[] = [
  'notes',
  'documents',
  'threads',
  'messages',
  'snippets',
  'contacts',
  'organizations',
  'pipeline',
  'tasks',
  'transactions',
  'vault',
  'inbox',
  'activity',
]

const DEMO_ANSWER = (prompt: string): string =>
  [
    'Tryb lokalny nie wysyła zapytań do modelu.',
    `Zapisane zapytanie: „${prompt.slice(0, 160)}”.`,
    'Aby uzyskać odpowiedź z modelu, ustaw tryb API i uruchom backend Django.',
  ].join('\n\n')

const readJson = <T>(key: string): T | null => {
  try {
    const raw = localStorage.getItem(key)
    return raw ? (JSON.parse(raw) as T) : null
  } catch {
    return null
  }
}

const ensureWorkspace = (): Workspace => {
  const stored = readJson<Workspace>(WORKSPACE_KEY)
  if (stored) return stored
  const workspace: Workspace = {
    id: id(),
    name: 'Moja przestrzeń',
    slug: 'moja-przestrzen',
    plan: 'free',
    createdAt: now(),
  }
  localStorage.setItem(WORKSPACE_KEY, JSON.stringify(workspace))
  return workspace
}

const ensureData = (): WorkspaceData => {
  const stored = readJson<WorkspaceData>(DATA_KEY)
  if (!stored) return emptyData()
  const base = emptyData()
  for (const key of COLLECTIONS) {
    if (!Array.isArray(stored[key])) (stored[key] as unknown[]) = base[key]
  }
  return stored
}

const writeData = (data: WorkspaceData) => {
  localStorage.setItem(DATA_KEY, JSON.stringify(data))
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
      : 'Uruchamianie poza przeglądarką wymaga backendu Django.'
  return {
    output: `${echo}\nPlik: ${lines} linii, ${source.length} znaków.\n\n${source.slice(0, 400)}`,
    failed: false,
    durationMs: Math.round(performance.now() - started),
  }
}

export const createLocalRepository = (): Repository => {
  ensureWorkspace()
  ensureData()

  return {
    mode: 'local',

    async loadWorkspace() {
      return ensureWorkspace()
    },

    async loadData() {
      return ensureData()
    },

    async save(collection: CollectionKey, items: unknown[]) {
      const data = ensureData()
      ;(data[collection] as unknown[]) = items
      writeData(data)
    },

    async *streamChat(_threadId: string, prompt: string, signal: AbortSignal) {
      const answer = DEMO_ANSWER(prompt)
      for (const word of answer.split(' ')) {
        if (signal.aborted) return
        await new Promise((resolve) => setTimeout(resolve, 18))
        yield `${word} `
      }
    },

    async runCode(language: string, source: string) {
      return localScript(language, source)
    },
  }
}

export const clearLocalData = (): void => {
  localStorage.removeItem(DATA_KEY)
  localStorage.removeItem(WORKSPACE_KEY)
}
