import { beforeEach, describe, expect, it } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { useWorkspaceStore } from '@/stores/workspace'

describe('workspace store', () => {
  beforeEach(() => {
    localStorage.clear()
    sessionStorage.clear()
    setActivePinia(createPinia())
  })

  it('dodaje, aktualizuje i usuwa notatkę', async () => {
    const store = useWorkspaceStore()
    await store.hydrate()

    const note = store.createNote()
    expect(store.data.notes).toHaveLength(1)

    store.update('notes', note.id, { title: 'Architektura', pinned: true })
    expect(store.data.notes[0].title).toBe('Architektura')
    expect(store.data.notes[0].pinned).toBe(true)

    store.remove('notes', note.id)
    expect(store.data.notes).toHaveLength(0)
  })

  it('zapisuje aktywność przy uruchomieniu kodu', async () => {
    const store = useWorkspaceStore()
    await store.hydrate()

    const snippet = await store.runSnippet('javascript', 'console.log(1)')
    expect(snippet.language).toBe('javascript')
    expect(store.data.snippets).toHaveLength(1)
    expect(store.data.activity.some((entry) => entry.title === 'Uruchomienie kodu')).toBe(true)
  })

  it('zmienia nazwę przestrzeni i generuje slug', async () => {
    const store = useWorkspaceStore()
    await store.hydrate()
    store.renameWorkspace('Zespół Produktu')
    expect(store.workspace.slug).toBe('zespol-produktu')
  })
})
