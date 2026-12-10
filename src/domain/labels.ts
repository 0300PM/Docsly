import type { PipelineStageId, Priority, RecordStatus, TaskStatus } from './models'

export const PRIORITY_LABEL: Record<Priority, string> = {
  low: 'Niski',
  medium: 'Średni',
  high: 'Wysoki',
  critical: 'Krytyczny',
}

export const PRIORITY_ORDER: Record<Priority, number> = {
  critical: 0,
  high: 1,
  medium: 2,
  low: 3,
}

export const TASK_STATUS_LABEL: Record<TaskStatus, string> = {
  pending: 'Do zrobienia',
  'in-progress': 'W toku',
  completed: 'Gotowe',
  cancelled: 'Anulowane',
}

export const CONTACT_STATUS_LABEL: Record<RecordStatus, string> = {
  hot: 'Gorący',
  warm: 'Ciepły',
  cold: 'Zimny',
}

export const PIPELINE_STAGES: { id: PipelineStageId; label: string }[] = [
  { id: 'discovery', label: 'Rozpoznanie' },
  { id: 'proposal', label: 'Oferta' },
  { id: 'negotiation', label: 'Negocjacje' },
  { id: 'won', label: 'Wygrane' },
  { id: 'lost', label: 'Przegrane' },
]

export const STAGE_PROBABILITY: Record<PipelineStageId, number> = {
  discovery: 15,
  proposal: 40,
  negotiation: 65,
  won: 100,
  lost: 0,
}

export const DOCUMENT_KIND_LABEL: Record<string, string> = {
  doc: 'Dokument',
  sheet: 'Arkusz',
  board: 'Tablica',
  spec: 'Specyfikacja',
}

export const RUNNABLE_LANGUAGES = [
  { id: 'python', label: 'Python', runtime: 'python', version: '3.10.0', filename: 'main.py' },
  { id: 'typescript', label: 'TypeScript', runtime: 'typescript', version: '5.0.3', filename: 'main.ts' },
  { id: 'javascript', label: 'JavaScript', runtime: 'javascript', version: '18.15.0', filename: 'main.js' },
  { id: 'go', label: 'Go', runtime: 'go', version: '1.16.2', filename: 'main.go' },
  { id: 'rust', label: 'Rust', runtime: 'rust', version: '1.68.2', filename: 'main.rs' },
  { id: 'cpp', label: 'C++', runtime: 'c++', version: '10.2.0', filename: 'main.cpp' },
  { id: 'csharp', label: 'C#', runtime: 'csharp', version: '6.12.0', filename: 'main.cs' },
  { id: 'java', label: 'Java', runtime: 'java', version: '15.0.2', filename: 'Main.java' },
  { id: 'bash', label: 'Bash', runtime: 'bash', version: '5.2.0', filename: 'main.sh' },
] as const

export type RunnableLanguageId = (typeof RUNNABLE_LANGUAGES)[number]['id']

export const languageById = (languageId: string) =>
  RUNNABLE_LANGUAGES.find((language) => language.id === languageId) ?? RUNNABLE_LANGUAGES[0]
