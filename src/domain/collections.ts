import type { CollectionKey } from '@/domain/models'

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
export const API_URL = 'http://127.0.0.1:8000'
export const API_CREDENTIALS = { email: 'dev@docsly.local', password: 'docsly-dev' }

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
