export interface AppError {
  id: string
  context: string
  message: string
}

const SECRET_PATTERN = /(token|password|secret|authorization|key)=?[^\s&]*/gi

export const normaliseError = (error: unknown, context: string): AppError => ({
  id: `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
  context,
  message: userMessage(error),
})

export const userMessage = (error: unknown): string => {
  if (error instanceof Error) return sanitise(error.message)
  if (typeof error === 'string') return sanitise(error)
  return 'Nieoczekiwany błąd. Spróbuj ponownie.'
}

const sanitise = (message: string): string =>
  message.replace(SECRET_PATTERN, '$1=***').slice(0, 300)
