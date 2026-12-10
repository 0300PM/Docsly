import { defineStore } from 'pinia'
import { computed, ref, watch } from 'vue'
import { emptyData, id, now } from '@/domain/models'
import type {
  ActivityEntry,
  ActivityType,
  ChatMessage,
  CollectionKey,
  Note,
  Snippet,
  Workspace,
  WorkspaceData,
} from '@/domain/models'
import { createApiRepository } from '@/lib/api-repository'
import { createLocalRepository } from '@/lib/local-repository'
import type { Repository } from '@/lib/repository'
import { useSettingsStore } from './settings'

type Field<K extends CollectionKey> = Omit<WorkspaceData[K][number], 'id' | 'createdAt' | 'updatedAt'>

const defaults = (): WorkspaceData => emptyData()

export const useWorkspaceStore = defineStore('workspace', () => {
  const settings = useSettingsStore()

  const workspace = ref<Workspace>({
    id: '',
    name: 'Moja przestrzeń',
    slug: 'moja-przestrzen',
    plan: 'free',
    createdAt: now(),
  })
  const data = ref<WorkspaceData>(defaults())
  const ready = ref(false)
  const syncing = ref(false)
  const lastSyncError = ref('')
  const search = ref('')

  const repository = computed<Repository>(() =>
    settings.settings.viewMode === 'public'
      ? createApiRepository({
          baseUrl: settings.settings.gatewayUrl,
          token: sessionStorage.getItem('docsly.token') ?? '',
        })
      : createLocalRepository(),
  )

  const collections = computed(() => ({
    notes: data.value.notes,
    documents: data.value.documents,
    threads: data.value.threads,
    messages: data.value.messages,
    snippets: data.value.snippets,
    contacts: data.value.contacts,
    organizations: data.value.organizations,
    pipeline: data.value.pipeline,
    tasks: data.value.tasks,
    transactions: data.value.transactions,
    vault: data.value.vault,
    inbox: data.value.inbox,
    activity: data.value.activity,
  }))

  const persistTimers = new Map<CollectionKey, ReturnType<typeof setTimeout>>()

  const persist = (key: CollectionKey) => {
    const current = persistTimers.get(key)
    if (current) clearTimeout(current)
    persistTimers.set(
      key,
      setTimeout(async () => {
        persistTimers.delete(key)
        if (settings.settings.viewMode === 'public') {
          try {
            await repository.value.save(key, data.value[key])
            lastSyncError.value = ''
          } catch (error) {
            lastSyncError.value = error instanceof Error ? error.message : String(error)
          }
        }
      }, 320),
    )
  }

  const replace = <K extends CollectionKey>(key: K, items: WorkspaceData[K]) => {
    ;(data.value[key] as unknown) = items
    persist(key)
  }

  const log = (type: ActivityType, title: string, detail = '') => {
    const entry: ActivityEntry = {
      id: id(),
      type,
      title,
      detail,
      actor: 'Ty',
      createdAt: now(),
    }
    replace('activity', [entry, ...data.value.activity].slice(0, 200))
  }

  const add = <K extends CollectionKey>(key: K, fields: Field<K>): WorkspaceData[K][number] => {
    const stamp = now()
    const entity = { id: id(), createdAt: stamp, updatedAt: stamp, ...fields } as WorkspaceData[K][number]
    replace(key, [entity, ...data.value[key]] as unknown as WorkspaceData[K])
    return entity
  }

  const update = <K extends CollectionKey>(
    key: K,
    entityId: string,
    patch: Partial<WorkspaceData[K][number]>,
  ): void => {
    replace(
      key,
      data.value[key].map((item) =>
        (item as { id: string }).id === entityId
          ? ({ ...item, ...patch, updatedAt: now() } as WorkspaceData[K][number])
          : item,
      ) as unknown as WorkspaceData[K],
    )
  }

  const remove = <K extends CollectionKey>(key: K, entityId: string): void => {
    replace(
      key,
      data.value[key].filter((item) => (item as { id: string }).id !== entityId) as unknown as WorkspaceData[K],
    )
  }

  const hydrate = async () => {
    syncing.value = true
    try {
      const repo = repository.value
      workspace.value = await repo.loadWorkspace()
      data.value = await repo.loadData()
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
  }

  const streamChat = async (threadId: string, prompt: string, signal: AbortSignal): Promise<string> => {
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
    replace('messages', [...data.value.messages, userMessage, assistantMessage])

    const thread = data.value.threads.find((item) => item.id === threadId)
    if (thread && thread.title === 'Nowa rozmowa') {
      update('threads', threadId, { title: prompt.slice(0, 48) })
    }

    let answer = ''
    try {
      for await (const chunk of repository.value.streamChat(threadId, prompt, signal)) {
        answer += chunk
        update('messages', assistantMessage.id, { content: answer })
      }
    } catch (error) {
      if (!signal.aborted) {
        answer = `Nie udało się pobrać odpowiedzi: ${error instanceof Error ? error.message : String(error)}`
        update('messages', assistantMessage.id, { content: answer })
      }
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
    } as unknown as Field<'snippets'>)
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
    } as unknown as Field<'notes'>)

  watch(
    () => settings.settings.viewMode,
    async () => {
      await hydrate()
    },
  )

  return {
    workspace,
    data,
    ready,
    syncing,
    lastSyncError,
    search,
    collections,
    repository,
    hydrate,
    renameWorkspace,
    add,
    update,
    remove,
    replace,
    log,
    streamChat,
    runSnippet,
    createNote,
  }
})

const slugify = (value: string): string =>
  value
    .toLocaleLowerCase()
    .replace(/ł/g, 'l')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '')
    .slice(0, 48) || 'workspace'
