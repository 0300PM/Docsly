import { API_CREDENTIALS, TOKEN_KEY } from '@/domain/collections'
import { readSession, writeSession } from './storage'

interface TokenResponse {
  access: string
  expiresIn: number
}

let pending: Promise<string> | null = null

const isFresh = (): boolean => Boolean(readSession(TOKEN_KEY))

const requestToken = async (baseUrl: string): Promise<string> => {
  const response = await fetch(`${baseUrl}/api/auth/token/`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ email: API_CREDENTIALS.email, password: API_CREDENTIALS.password }),
  })
  if (!response.ok) throw new Error(`Logowanie do API nie powiodło się (${response.status})`)
  const payload = (await response.json()) as TokenResponse
  writeSession(TOKEN_KEY, payload.access)
  return payload.access
}

export const ensureToken = async (baseUrl: string, force = false): Promise<string> => {
  if (!force && isFresh()) return readSession(TOKEN_KEY)
  pending ??= requestToken(baseUrl).finally(() => {
    pending = null
  })
  return pending
}

export const clearToken = (): void => writeSession(TOKEN_KEY, '')
