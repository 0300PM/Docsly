const isBrowser = (): boolean => typeof localStorage !== 'undefined'

export const readStored = <T>(key: string, fallback: T): T => {
  if (!isBrowser()) return fallback
  try {
    const raw = localStorage.getItem(key)
    return raw ? (JSON.parse(raw) as T) : fallback
  } catch {
    return fallback
  }
}

export const readStoredRaw = (key: string): string | null => {
  if (!isBrowser()) return null
  try {
    return localStorage.getItem(key)
  } catch {
    return null
  }
}

export const writeStored = (key: string, value: unknown): void => {
  if (!isBrowser()) return
  try {
    localStorage.setItem(key, JSON.stringify(value))
  } catch {
    return
  }
}

export const removeStored = (key: string): void => {
  if (!isBrowser()) return
  try {
    localStorage.removeItem(key)
  } catch {
    return
  }
}

export const readSession = (key: string): string => {
  if (typeof sessionStorage === 'undefined') return ''
  try {
    return sessionStorage.getItem(key) ?? ''
  } catch {
    return ''
  }
}

export const writeSession = (key: string, value: string): void => {
  if (typeof sessionStorage === 'undefined') return
  try {
    if (value) sessionStorage.setItem(key, value)
    else sessionStorage.removeItem(key)
  } catch {
    return
  }
}

export const createDebouncer = (delay: number) => {
  const timers = new Map<string, ReturnType<typeof setTimeout>>()

  return {
    schedule(key: string, task: () => void): void {
      const current = timers.get(key)
      if (current) clearTimeout(current)
      timers.set(
        key,
        setTimeout(() => {
          timers.delete(key)
          task()
        }, delay),
      )
    },
    flush(key: string, task: () => void): void {
      const current = timers.get(key)
      if (current) clearTimeout(current)
      timers.delete(key)
      task()
    },
    cancel(key: string): void {
      const current = timers.get(key)
      if (current) clearTimeout(current)
      timers.delete(key)
    },
    cancelAll(): void {
      for (const timer of timers.values()) clearTimeout(timer)
      timers.clear()
    },
    get size(): number {
      return timers.size
    },
  }
}
