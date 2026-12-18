import { defineStore } from 'pinia'
import { computed, onScopeDispose, ref, shallowRef, watch } from 'vue'
import { slugify } from '@/domain/collections'
import { emptyData, id, now } from '@/domain/models'
import type {
  ActivityEntry,
  ActivityType,
  AssistantStatus,
  ChatMessage,
  CollectionKey,
  Note,
  Snippet,
  Workspace,
  WorkspaceData,
} from '@/domain/models'
import { createApiRepository } from '@/lib/api-repository'
import { createLocalRepository, saveLocalWorkspace } from '@/lib/local-repository'
import type { Repository } from '@/lib/repository'
import { createDebouncer } from '@/lib/storage'
import { useSettingsStore } from './settings'

type Entity<K extends CollectionKey> = WorkspaceData[K][number]
type Field<K extends CollectionKey> = Omit<Entity<K>, 'id' | 'createdAt' | 'updatedAt'>

const PERSIST_DELAY = 320

const createWorkspace = (): Workspace => ({
  id: '',
  name: 'Moja przestrzeń',
  slug: 'moja-przestrzen',
  plan: 'free',
  createdAt: now(),
})

export const useWorkspaceStore = defineStore('workspace', () => {
  const settings = useSettingsStore()

  const workspace = ref<Workspace>(createWorkspace())
  const data = shallowRef<WorkspaceData>(emptyData())
  const ready = ref(false)
  const syncing = ref(false)
  const lastSyncError = ref('')
  const search = ref('')
  const pendingCount = ref(0)

  const repository = computed<Repository>(() =>
    settings.settings.viewMode === 'public'
      ? createApiRepository({ baseUrl: settings.settings.gatewayUrl })
      : createLocalRepository(),
  )

  const writes = createDebouncer(PERSIST_DELAY)

  const commit = <K extends CollectionKey>(key: K, items: WorkspaceData[K]) => {
    data.value = { ...data.value, [key]: items } as WorkspaceData
    const repo = repository.value
    writes.schedule(key, () => {
      pendingCount.value += 1
      void repo.save(key, items as unknown[]).then(
        () => {
          lastSyncError.value = ''
          pendingCount.value = Math.max(0, pendingCount.value - 1)
        },
        (error: unknown) => {
          lastSyncError.value = error instanceof Error ? error.message : String(error)
          pendingCount.value = Math.max(0, pendingCount.value - 1)
        },
      )
    })
  }

  const flushWrites = () => {
    writes.flush('all', () => repository.value.flush?.())
  }

  const add = <K extends CollectionKey>(key: K, fields: Field<K>): Entity<K> => {
    const stamp = now()
    const entity = { id: id(), createdAt: stamp, updatedAt: stamp, ...fields } as Entity<K>
    commit(key, [entity, ...data.value[key]] as WorkspaceData[K])
    return entity
  }

  const update = <K extends CollectionKey>(
    key: K,
    entityId: string,
    patch: Partial<Entity<K>>,
  ): void => {
    const items = data.value[key].map((item) =>
      (item as { id: string }).id === entityId
        ? ({ ...item, ...patch, updatedAt: now() } as Entity<K>)
        : item,
    ) as WorkspaceData[K]
    commit(key, items)
  }

  const remove = <K extends CollectionKey>(key: K, entityId: string): void => {
    commit(
      key,
      data.value[key].filter(
        (item) => (item as { id: string }).id !== entityId,
      ) as WorkspaceData[K],
    )
  }

  const replace = <K extends CollectionKey>(key: K, items: WorkspaceData[K]): void => {
    commit(key, items)
  }

  const log = (type: ActivityType, title: string, detail = '') => {
    const entry: ActivityEntry = { id: id(), type, title, detail, actor: 'Ty', createdAt: now() }
    commit('activity', [entry, ...data.value.activity].slice(0, 200))
  }

  const hydrate = async () => {
    const repo = repository.value
    syncing.value = true
    try {
      const [loadedWorkspace, loadedData] = await Promise.all([
        repo.loadWorkspace(),
        repo.loadData(),
      ])
      workspace.value = loadedWorkspace
      data.value = loadedData
      lastSyncError.value = ''
    } catch (error) {
      lastSyncError.value = error instanceof Error ? error.message : String(error)
    } finally {
      syncing.value = false
      ready.value = true
    }
  }

  const renameWorkspace = (name: string) => {
    workspace.value = { ...workspace.value, name, slug: slugify(name) }
    saveLocalWorkspace(workspace.value)
    const rename = repository.value.renameWorkspace
    if (rename) void rename.call(repository.value, name)
  }

  const loadAssistantStatus = async (): Promise<AssistantStatus | null> => {
    const load = repository.value.loadAssistantStatus
    if (!load) return null
    try {
      return await load.call(repository.value)
    } catch {
      return null
    }
  }

  const streamChat = async (
    threadId: string,
    prompt: string,
    signal: AbortSignal,
  ): Promise<string> => {
    const userMessage: ChatMessage = {
      id: id(),
      threadId,
      role: 'user',
      content: prompt,
      createdAt: now(),
    }
    const assistantMessage: ChatMessage = {
      id: id(),
      threadId,
      role: 'assistant',
      content: '',
      createdAt: now(),
    }
    commit('messages', [...data.value.messages, userMessage, assistantMessage])

    const thread = data.value.threads.find((item) => item.id === threadId)
    if (thread?.title === 'Nowa rozmowa')
      update('threads', threadId, { title: prompt.slice(0, 48) })

    let answer = ''
    const finish = () => {
      if (!answer) return
      const message = data.value.messages.find((item) => item.id === assistantMessage.id)
      if (message && message.content !== answer)
        update('messages', assistantMessage.id, { content: answer })
    }
    try {
      for await (const chunk of repository.value.streamChat(threadId, prompt, signal)) {
        answer += chunk
        update('messages', assistantMessage.id, { content: answer })
      }
      finish()
    } catch (error) {
      if (signal.aborted) return answer
      answer = `Nie udało się pobrać odpowiedzi: ${error instanceof Error ? error.message : String(error)}`
      update('messages', assistantMessage.id, { content: answer })
    }
    update('threads', threadId, { updatedAt: now() })
    log('note', 'Zapytanie do asystenta', prompt.slice(0, 80))
    return answer
  }

  const runSnippet = async (language: string, source: string): Promise<Snippet> => {
    const result = await repository.value.runCode(language, source)
    const snippet = add('snippets', {
      title: `${language} · ${new Date().toLocaleTimeString(settings.settings.locale)}`,
      language,
      source,
      output: result.output,
      failed: result.failed,
      durationMs: result.durationMs,
    } as Field<'snippets'>)
    log('deploy', 'Uruchomienie kodu', language)
    return snippet
  }

  const createNote = (): Note =>
    add('notes', {
      title: 'Bez tytułu',
      body: '',
      tags: [],
      pinned: false,
      folder: 'Notatki',
    } as Field<'notes'>)

  watch(
    () => settings.settings.viewMode,
    () => {
      void hydrate()
    },
  )

  const onHide = () => flushWrites()
  if (typeof document !== 'undefined') document.addEventListener('visibilitychange', onHide)
  if (typeof window !== 'undefined') window.addEventListener('pagehide', onHide)

  onScopeDispose(() => {
    document.removeEventListener('visibilitychange', onHide)
    window.removeEventListener('pagehide', onHide)
    flushWrites()
    repository.value.dispose?.()
  })

  return {
    workspace,
    data,
    ready,
    syncing,
    lastSyncError,
    search,
    pendingCount,
    repository,
    hydrate,
    renameWorkspace,
    loadAssistantStatus,
    add,
    update,
    remove,
    replace,
    log,
    streamChat,
    runSnippet,
    createNote,
    flushWrites,
  }
})
