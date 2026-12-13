import { useRoute, useRouter } from 'vue-router'
import { NAV_ITEMS } from '@/router/navigation'
import { useUiStore } from '@/stores/ui'
import { useWorkspaceStore } from '@/stores/workspace'
import { isTypingTarget } from '@/lib/a11y'

const SEQUENCE_TIMEOUT = 900

export const useGlobalShortcuts = () => {
  const ui = useUiStore()
  const workspace = useWorkspaceStore()
  const router = useRouter()
  const route = useRoute()

  let sequence = ''
  let lastKeyAt = 0
  let controller: AbortController | null = null

  const navigate = (key: string) => {
    const item = NAV_ITEMS.find((entry) => entry.shortcut === `g ${key}`)
    if (!item) return false
    void router.push(item.path)
    return true
  }

  const onKeydown = (event: KeyboardEvent) => {
    if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
      event.preventDefault()
      ui.toggleCommand()
      return
    }

    if (
      event.defaultPrevented ||
      event.metaKey ||
      event.ctrlKey ||
      event.altKey ||
      isTypingTarget(event.target)
    ) {
      return
    }

    const key = event.key.toLowerCase()

    if (key === 'g') {
      sequence = 'g'
      lastKeyAt = Date.now()
      return
    }

    const inSequence = sequence === 'g' && Date.now() - lastKeyAt < SEQUENCE_TIMEOUT
    sequence = ''
    if (inSequence && navigate(key)) {
      event.preventDefault()
      return
    }

    if (route.name === 'dashboard' && key === 'n') {
      event.preventDefault()
      workspace.createNote()
      void router.push('/notatki')
    }
  }

  const bind = () => {
    controller = new AbortController()
    window.addEventListener('keydown', onKeydown, { signal: controller.signal })
  }

  const unbind = () => {
    controller?.abort()
    controller = null
  }

  return { bind, unbind }
}
