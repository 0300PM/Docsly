import type { CollectionKey } from '@/domain/models'

export const ASSISTANT_MODEL = 'google/gemma-4-12b-it'

const apiUrl = import.meta.env.VITE_API_URL?.trim() ?? ''
const apiCredentials = {
  email: import.meta.env.VITE_API_EMAIL?.trim() || 'dev@docsly.local',
  password: import.meta.env.VITE_API_PASSWORD?.trim() || 'docsly-dev',
}

export const COLLECTIONS: readonly CollectionKey[] = [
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

export const TOKEN_KEY = 'docsly.token'
export const API_URL = apiUrl.replace(/\/+$/, '') || 'http://127.0.0.1:8000'
export const API_CREDENTIALS = apiCredentials

export const withSlashTrimmed = (value: string): string => value.replace(/\/+$/, '')

export const slugify = (value: string): string =>
  value
    .toLocaleLowerCase()
    .replace(/ł/g, 'l')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '')
    .slice(0, 48) || 'workspace'
