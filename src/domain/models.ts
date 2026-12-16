export type Priority = 'low' | 'medium' | 'high' | 'critical'
export type RecordStatus = 'hot' | 'warm' | 'cold'
export type ActivityType = 'call' | 'email' | 'meeting' | 'task' | 'note' | 'deploy'
export type TaskStatus = 'pending' | 'in-progress' | 'completed' | 'cancelled'
export type TransactionType = 'income' | 'expense'
export type ChatRole = 'user' | 'assistant' | 'system'
export type PipelineStageId = 'discovery' | 'proposal' | 'negotiation' | 'won' | 'lost'
export type ThemeMode = 'dark' | 'light' | 'system'
export type ViewMode = 'workspace' | 'public'

export interface Workspace {
  id: string
  name: string
  slug: string
  plan: 'free' | 'pro' | 'team'
  createdAt: string
}

export interface User {
  id: string
  name: string
  email: string
  role: string
}

export interface Note {
  id: string
  title: string
  body: string
  tags: string[]
  pinned: boolean
  folder: string
  createdAt: string
  updatedAt: string
}

export type DocumentKind = 'doc' | 'sheet' | 'board' | 'spec'
export interface DocumentFile {
  id: string
  name: string
  kind: DocumentKind
  folder: string
  content: string
  size: number
  shared: boolean
  createdAt: string
  updatedAt: string
}

export interface ChatMessage {
  id: string
  threadId: string
  role: ChatRole
  content: string
  createdAt: string
}

export interface ChatThread {
  id: string
  title: string
  model: string
  createdAt: string
  updatedAt: string
}

export interface Snippet {
  id: string
  title: string
  language: string
  source: string
  output: string
  failed: boolean
  durationMs: number
  createdAt: string
}

export interface Contact {
  id: string
  name: string
  email: string
  phone: string
  organization: string
  role: string
  status: RecordStatus
  value: number
  source: string
  lastContact: string
  notes: string
}

export interface Organization {
  id: string
  name: string
  category: string
  size: string
  website: string
  createdAt: string
}

export interface PipelineItem {
  id: string
  title: string
  value: number
  stage: PipelineStageId
  probability: number
  contactId: string | null
  expectedCloseDate: string
  notes: string
}

export interface TaskItem {
  id: string
  title: string
  description: string
  priority: Priority
  status: TaskStatus
  tags: string[]
  dueDate: string | null
  createdAt: string
  updatedAt: string
}

export interface Transaction {
  id: string
  date: string
  type: TransactionType
  account: string
  category: string
  amount: number
  note: string
}

export interface VaultEntry {
  id: string
  service: string
  login: string
  secret: string
  notes: string
  createdAt: string
  updatedAt: string
}

export interface InboxMessage {
  id: string
  subject: string
  sender: string
  preview: string
  body: string
  read: boolean
  starred: boolean
  receivedAt: string
}

export interface ActivityEntry {
  id: string
  type: ActivityType
  title: string
  actor: string
  detail: string
  createdAt: string
}

export interface Settings {
  theme: ThemeMode
  locale: 'pl' | 'en'
  currency: string
  viewMode: ViewMode
  apiBaseUrl: string
  gatewayUrl: string
  reducedMotion: boolean
}

export interface AssistantStatus {
  provider: string
  model: string
  configured: boolean
}

export interface WorkspaceData {
  notes: Note[]
  documents: DocumentFile[]
  threads: ChatThread[]
  messages: ChatMessage[]
  snippets: Snippet[]
  contacts: Contact[]
  organizations: Organization[]
  pipeline: PipelineItem[]
  tasks: TaskItem[]
  transactions: Transaction[]
  vault: VaultEntry[]
  inbox: InboxMessage[]
  activity: ActivityEntry[]
}

export const emptyData = (): WorkspaceData => ({
  notes: [],
  documents: [],
  threads: [],
  messages: [],
  snippets: [],
  contacts: [],
  organizations: [],
  pipeline: [],
  tasks: [],
  transactions: [],
  vault: [],
  inbox: [],
  activity: [],
})

export type CollectionKey = keyof WorkspaceData

export const isCollectionKey = (value: string): value is CollectionKey => value in emptyData()

export const id = (): string =>
  typeof crypto !== 'undefined' && 'randomUUID' in crypto
    ? crypto.randomUUID()
    : `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`

export const now = (): string => new Date().toISOString()
