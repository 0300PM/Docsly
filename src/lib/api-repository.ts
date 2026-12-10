import { emptyData } from '@/domain/models'
import type { CollectionKey, Workspace, WorkspaceData } from '@/domain/models'
import type { Repository } from './repository'

interface ApiConfig {
  baseUrl: string
  token: string
}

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

const ENDPOINTS: Record<CollectionKey, string> = {
  notes: '/api/notes/',
  documents: '/api/documents/',
  threads: '/api/chat/threads/',
  messages: '/api/chat/messages/',
  snippets: '/api/sandbox/snippets/',
  contacts: '/api/crm/contacts/',
  organizations: '/api/crm/organizations/',
  pipeline: '/api/crm/pipeline/',
  tasks: '/api/tasks/',
  transactions: '/api/finance/transactions/',
  vault: '/api/vault/',
  inbox: '/api/inbox/',
  activity: '/api/activity/',
}

interface Paginated<T> {
  results?: T[]
  count?: number
}

const unwrap = <T>(payload: T[] | Paginated<T>): T[] =>
  Array.isArray(payload) ? payload : (payload.results ?? [])

const normaliseCollection = <K extends CollectionKey>(key: K, items: unknown[]): WorkspaceData[K] => {
  if (key === 'documents') {
    return items.map((item) => {
      const record = item as Record<string, unknown>
      return { ...record, size: Number(record.size ?? 0), shared: Boolean(record.shared) }
    }) as WorkspaceData[K]
  }
  return items as WorkspaceData[K]
}

const toPayload = <K extends CollectionKey>(key: K, items: unknown[]): unknown[] => {
  if (key === 'documents') {
    return items.map((item) => {
      const { ...record } = item as Record<string, unknown>
      return record
    })
  }
  return items
}

export const createApiRepository = (config: ApiConfig): Repository => {
  const request = async <T>(path: string, init: RequestInit = {}): Promise<T> => {
    const response = await fetch(`${config.baseUrl.replace(/\/$/, '')}${path}`, {
      ...init,
      headers: {
        'content-type': 'application/json',
        authorization: `Bearer ${config.token}`,
        ...(init.headers ?? {}),
      },
    })
    if (!response.ok) {
      const detail = await response.text().catch(() => '')
      throw new Error(`API ${response.status}: ${detail.slice(0, 200) || response.statusText}`)
    }
    if (response.status === 204) return undefined as T
    return (await response.json()) as T
  }

  const replace = async (key: CollectionKey, items: unknown[]): Promise<void> => {
    const endpoint = ENDPOINTS[key]
    const existing = unwrap(await request<unknown[] | Paginated<unknown>>(endpoint))
    const keep = new Set(items.map((item) => (item as { id: string }).id))
    const payloads = toPayload(key, items)
    await Promise.all(
      payloads.map((item) => {
        const record = item as { id: string }
        const method = existing.some((current) => (current as { id: string }).id === record.id)
          ? 'PATCH'
          : 'POST'
        return request(`${endpoint}${method === 'PATCH' ? `${record.id}/` : ''}`, {
          method,
          body: JSON.stringify(record),
        })
      }),
    )
    await Promise.all(
      existing
        .filter((current) => !keep.has((current as { id: string }).id))
        .map((current) => request(`${endpoint}${(current as { id: string }).id}/`, { method: 'DELETE' })),
    )
  }

  return {
    mode: 'api',

    async loadWorkspace() {
      const payload = await request<Workspace & { id: string }>('/api/workspace/')
      return payload
    },

    async loadData() {
      const data = emptyData()
      const entries = await Promise.all(
        COLLECTIONS.map(async (key) => {
          const payload = await request<unknown[] | Paginated<unknown>>(ENDPOINTS[key])
          return [key, normaliseCollection(key, unwrap(payload))] as const
        }),
      )
      for (const [key, items] of entries) {
        ;(data[key] as unknown[]) = items
      }
      return data
    },

    async save(collection: CollectionKey, items: unknown[]) {
      await replace(collection, items)
    },

    async *streamChat(threadId: string, prompt: string, signal: AbortSignal) {
      const response = await fetch(
        `${config.baseUrl.replace(/\/$/, '')}/api/chat/threads/${threadId}/stream/`,
        {
          method: 'POST',
          headers: {
            'content-type': 'application/json',
            authorization: `Bearer ${config.token}`,
          },
          body: JSON.stringify({ prompt }),
          signal,
        },
      )
      if (!response.ok || !response.body) {
        throw new Error(`Strumień czatu niedostępny (${response.status})`)
      }
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      while (true) {
        const { value, done } = await reader.read()
        if (done) break
        yield decoder.decode(value, { stream: true })
      }
    },

    async runCode(language: string, source: string) {
      return request<{ output: string; failed: boolean; durationMs: number }>('/api/sandbox/run/', {
        method: 'POST',
        body: JSON.stringify({ language, source }),
      })
    },
  }
}
