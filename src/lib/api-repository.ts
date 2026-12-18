import { COLLECTIONS, withSlashTrimmed } from '@/domain/collections'
import { emptyData } from '@/domain/models'
import type { AssistantStatus, CollectionKey, Workspace, WorkspaceData } from '@/domain/models'
import { ensureToken } from './auth'
import type { Repository } from './repository'

interface ApiConfig {
  baseUrl: string
}

const ENDPOINTS: Record<CollectionKey, string> = {
  notes: '/api/notes/',
  documents: '/api/documents/',
  threads: '/api/chat/threads/',
  messages: '/api/chat/messages/',
  snippets: '/api/chat/snippets/',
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

interface SyncSnapshot {
  known: Set<string>
  items: Map<string, string>
}

const eventText = (event: string): string => {
  const data = event
    .split('\n')
    .filter((line) => line.startsWith('data:'))
    .map((line) => line.slice(5).trim())
    .join('')
  if (!data || data === '[DONE]') return ''
  try {
    const payload = JSON.parse(data) as { type?: string; text?: string; detail?: string }
    if (payload.type === 'error') return `\n${payload.detail ?? 'Błąd asystenta.'}`
    return payload.text ?? ''
  } catch {
    return data
  }
}

const unwrap = <T>(payload: T[] | Paginated<T>): T[] =>
  Array.isArray(payload) ? payload : (payload.results ?? [])

const toRecord = (item: unknown) => item as Record<string, unknown>

const normaliseItem = (key: CollectionKey, item: unknown): Record<string, unknown> => {
  const record = toRecord(item)
  if (key === 'documents')
    return { ...record, size: Number(record.size ?? 0), shared: Boolean(record.shared) }
  if (key === 'messages') return { ...record, threadId: String(record.threadId ?? '') }
  return record
}

const normaliseCollection = <K extends CollectionKey>(key: K, items: unknown[]): WorkspaceData[K] =>
  items.map((item) => normaliseItem(key, item)) as unknown as WorkspaceData[K]

const fingerprint = (value: unknown): string => JSON.stringify(value)

const throwResponseError = async (response: Response): Promise<never> => {
  const detail = await response.text().catch(() => '')
  throw new Error(`API ${response.status}: ${detail.slice(0, 200) || response.statusText}`)
}

export const createApiRepository = (config: ApiConfig): Repository => {
  const base = withSlashTrimmed(config.baseUrl)
  const snapshots = new Map<CollectionKey, SyncSnapshot>()
  const inflight = new Map<CollectionKey, Promise<void>>()
  const pending = new Map<CollectionKey, unknown[]>()
  let disposed = false

  const send = async (path: string, init: RequestInit, retry: boolean): Promise<Response> => {
    const token = await ensureToken(base, !retry)
    const response = await fetch(`${base}${path}`, {
      ...init,
      headers: {
        'content-type': 'application/json',
        authorization: `Bearer ${token}`,
        ...(init.headers ?? {}),
      },
    })
    if (response.status === 401 && retry) return send(path, init, false)
    return response
  }

  const request = async <T>(path: string, init: RequestInit = {}): Promise<T> => {
    const response = await send(path, init, true)
    if (!response.ok) await throwResponseError(response)
    if (response.status === 204) return undefined as T
    return (await response.json()) as T
  }

  const push = async (key: CollectionKey, items: unknown[]): Promise<void> => {
    const endpoint = ENDPOINTS[key]
    const snapshot = snapshots.get(key)
    const next: SyncSnapshot = { known: new Set(), items: new Map() }
    const writes: Promise<unknown>[] = []

    for (const item of items) {
      const record = item as { id: string }
      const body = fingerprint(normaliseItem(key, item))
      next.known.add(record.id)
      next.items.set(record.id, body)
      if (snapshot?.items.get(record.id) === body) continue
      const exists = snapshot?.known.has(record.id) ?? false
      writes.push(
        request(`${endpoint}${exists ? `${record.id}/` : ''}`, {
          method: exists ? 'PATCH' : 'POST',
          body,
        }),
      )
    }

    for (const id of snapshot?.known ?? []) {
      if (next.known.has(id)) continue
      writes.push(request(`${endpoint}${id}/`, { method: 'DELETE' }))
    }

    await Promise.all(writes)
    snapshots.set(key, next)
  }

  const flush = async (key: CollectionKey): Promise<void> => {
    if (disposed) return
    const running = inflight.get(key)
    if (running) {
      await running
      return
    }
    const items = pending.get(key)
    if (!items) return
    pending.delete(key)
    const task = push(key, items)
      .catch((error: unknown) => {
        pending.set(key, items)
        throw error
      })
      .finally(() => inflight.delete(key))
    inflight.set(key, task)
    await task
  }

  const loadCollection = async <K extends CollectionKey>(key: K) => {
    const payload = await request<unknown[] | Paginated<unknown>>(ENDPOINTS[key])
    const items = normaliseCollection(key, unwrap(payload))
    snapshots.set(key, {
      known: new Set(items.map((item) => (item as { id: string }).id)),
      items: new Map(
        items.map((item) => [(item as { id: string }).id, fingerprint(normaliseItem(key, item))]),
      ),
    })
    return items
  }

  return {
    mode: 'api',

    async loadWorkspace() {
      return request<Workspace>('/api/workspace/')
    },

    async loadAssistantStatus() {
      return request<AssistantStatus>('/api/chat/config/')
    },

    async renameWorkspace(name: string) {
      return request<Workspace>('/api/workspace/', {
        method: 'PATCH',
        body: JSON.stringify({ name }),
      })
    },

    async loadData() {
      const data = emptyData()
      const entries = await Promise.all(
        COLLECTIONS.map(async (key) => [key, await loadCollection(key)] as const),
      )
      for (const [key, items] of entries) (data[key] as unknown[]) = items
      return data
    },

    async save(collection: CollectionKey, items: unknown[]) {
      pending.set(collection, items)
      await flush(collection)
    },

    async *streamChat(threadId: string, prompt: string, signal: AbortSignal) {
      const response = await send(
        `/api/chat/threads/${threadId}/stream/`,
        { method: 'POST', body: JSON.stringify({ prompt }), signal },
        true,
      )
      if (!response.ok || !response.body) {
        throw new Error(`Strumień czatu niedostępny (${response.status})`)
      }
      const reader = response.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''
      while (true) {
        const { value, done } = await reader.read()
        if (done) break
        buffer += decoder.decode(value, { stream: true })
        const events = buffer.split('\n\n')
        buffer = events.pop() ?? ''
        for (const event of events) {
          const text = eventText(event)
          if (text) yield text
        }
      }
      const trailing = eventText(buffer)
      if (trailing) yield trailing
    },

    async runCode(language: string, source: string) {
      return request<{ output: string; failed: boolean; durationMs: number }>('/api/sandbox/run/', {
        method: 'POST',
        body: JSON.stringify({ language, source }),
      })
    },

    dispose() {
      disposed = true
      pending.clear()
    },
  }
}
