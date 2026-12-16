import type {
  ActivityEntry,
  ActivityType,
  AssistantStatus,
  ChatMessage,
  ChatThread,
  CollectionKey,
  Contact,
  DocumentFile,
  InboxMessage,
  Note,
  Organization,
  PipelineItem,
  Snippet,
  TaskItem,
  Transaction,
  VaultEntry,
  Workspace,
  WorkspaceData,
} from '@/domain/models'

export interface Repository {
  readonly mode: 'local' | 'api'
  loadWorkspace(): Promise<Workspace>
  renameWorkspace?(name: string): Promise<Workspace>
  loadData(): Promise<WorkspaceData>
  loadAssistantStatus?(): Promise<AssistantStatus>
  save(collection: CollectionKey, items: unknown[]): Promise<void>
  streamChat(threadId: string, prompt: string, signal: AbortSignal): AsyncIterable<string>
  runCode(
    language: string,
    source: string,
  ): Promise<{ output: string; failed: boolean; durationMs: number }>
  flush?(): void
  dispose?(): void
}

export type EntityMap = {
  notes: Note
  documents: DocumentFile
  threads: ChatThread
  messages: ChatMessage
  snippets: Snippet
  contacts: Contact
  organizations: Organization
  pipeline: PipelineItem
  tasks: TaskItem
  transactions: Transaction
  vault: VaultEntry
  inbox: InboxMessage
  activity: ActivityEntry
}

export type ActivityInput = { type: ActivityType; title: string; detail?: string }
