import type { ChatMessage } from '@/domain/models'

export type SocketStatus = 'idle' | 'connecting' | 'open' | 'closed' | 'error'

interface SocketOptions {
  url: string
  token: string
  onMessage: (message: ChatMessage) => void
  onStatus?: (status: SocketStatus) => void
  reconnectDelay?: number
  maxDelay?: number
}

const buildUrl = (base: string, token: string): string => {
  const url = new URL(base)
  url.protocol = url.protocol === 'https:' ? 'wss:' : 'ws:'
  url.searchParams.set('token', token)
  return url.toString()
}

export const createThreadSocket = (options: SocketOptions) => {
  const target = buildUrl(options.url, options.token)
  const baseDelay = options.reconnectDelay ?? 800
  const maxDelay = options.maxDelay ?? 15000
  let socket: WebSocket | null = null
  let attempt = 0
  let closed = false
  let timer: ReturnType<typeof setTimeout> | null = null

  const notify = (status: SocketStatus) => options.onStatus?.(status)

  const schedule = () => {
    if (closed) return
    attempt += 1
    const delay = Math.min(baseDelay * 2 ** (attempt - 1), maxDelay)
    timer = setTimeout(connect, delay)
  }

  const connect = () => {
    if (closed) return
    notify('connecting')
    socket = new WebSocket(target)

    socket.onopen = () => {
      attempt = 0
      notify('open')
    }

    socket.onmessage = (event) => {
      try {
        const payload = JSON.parse(event.data) as ChatMessage & { type?: string }
        if (payload.type === 'message' || payload.role) options.onMessage(payload)
      } catch {
        notify('error')
      }
    }

    socket.onerror = () => notify('error')
    socket.onclose = () => {
      notify('closed')
      socket = null
      schedule()
    }
  }

  connect()

  return {
    send: (payload: unknown) => {
      if (socket?.readyState === WebSocket.OPEN) socket.send(JSON.stringify(payload))
    },
    close: () => {
      closed = true
      if (timer) clearTimeout(timer)
      socket?.close()
      socket = null
      notify('idle')
    },
    get status(): SocketStatus {
      return socket?.readyState === WebSocket.OPEN ? 'open' : closed ? 'closed' : 'connecting'
    },
  }
}
