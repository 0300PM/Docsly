import { dateFormatter, numberFormatter, relativeFormatter } from '@/lib/formatters'
import type { PipelineItem, Priority, TaskItem, Transaction } from './models'

const dayMs = 86_400_000

export const startOfDay = (value: Date): Date =>
  new Date(value.getFullYear(), value.getMonth(), value.getDate())

export const money = (value: number, currency = 'PLN', locale = 'pl-PL'): string =>
  numberFormatter(locale, {
    style: 'currency',
    currency,
    maximumFractionDigits: value % 1 === 0 ? 0 : 2,
  }).format(value)

export const compactNumber = (value: number, locale = 'pl-PL'): string =>
  numberFormatter(locale, { notation: 'compact', maximumFractionDigits: 1 }).format(value)

export const relativeTime = (iso: string, locale = 'pl-PL'): string => {
  if (!iso) return '—'
  const diff = new Date(iso).getTime() - Date.now()
  const units: [Intl.RelativeTimeFormatUnit, number][] = [
    ['year', 31_536_000_000],
    ['month', 2_592_000_000],
    ['day', dayMs],
    ['hour', 3_600_000],
    ['minute', 60_000],
    ['second', 1000],
  ]
  const formatter = relativeFormatter(locale)
  for (const [unit, size] of units) {
    if (Math.abs(diff) >= size || unit === 'second') {
      return formatter.format(Math.round(diff / size), unit)
    }
  }
  return '—'
}

export const formatDate = (iso: string | null, locale = 'pl-PL'): string =>
  iso
    ? dateFormatter(locale, { day: '2-digit', month: 'short', year: 'numeric' }).format(
        new Date(iso),
      )
    : '—'

export const formatDateTime = (iso: string, locale = 'pl-PL'): string =>
  dateFormatter(locale, {
    day: '2-digit',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  }).format(new Date(iso))

export const formatLongDate = (iso: string, locale = 'pl-PL'): string =>
  dateFormatter(locale, { day: '2-digit', month: 'long', year: 'numeric' }).format(new Date(iso))

export const isOverdue = (task: TaskItem): boolean =>
  Boolean(
    task.dueDate &&
    task.status !== 'completed' &&
    task.status !== 'cancelled' &&
    new Date(task.dueDate).getTime() < startOfDay(new Date()).getTime(),
  )

export const isDueToday = (task: TaskItem): boolean => {
  if (!task.dueDate) return false
  const due = startOfDay(new Date(task.dueDate)).getTime()
  return due === startOfDay(new Date()).getTime()
}

export const taskScore = (task: TaskItem): number =>
  PRIORITY_WEIGHT[task.priority] + (isOverdue(task) ? 1000 : 0) + (isDueToday(task) ? 500 : 0)

const PRIORITY_WEIGHT: Record<Priority, number> = {
  critical: 300,
  high: 200,
  medium: 100,
  low: 0,
}

export const sortTasks = (tasks: TaskItem[]): TaskItem[] =>
  [...tasks].sort((a, b) => {
    const doneA = a.status === 'completed' || a.status === 'cancelled' ? 1 : 0
    const doneB = b.status === 'completed' || b.status === 'cancelled' ? 1 : 0
    if (doneA !== doneB) return doneA - doneB
    const score = taskScore(b) - taskScore(a)
    if (score !== 0) return score
    return (a.dueDate ?? '9999').localeCompare(b.dueDate ?? '9999')
  })

export const taskCompletion = (tasks: TaskItem[]): number => {
  if (!tasks.length) return 0
  const done = tasks.filter((task) => task.status === 'completed').length
  return Math.round((done / tasks.length) * 100)
}

export const pipelineTotals = (items: PipelineItem[]) => {
  const open = items.filter((item) => item.stage !== 'won' && item.stage !== 'lost')
  const won = items.filter((item) => item.stage === 'won')
  const lost = items.filter((item) => item.stage === 'lost')
  const openValue = open.reduce((sum, item) => sum + item.value, 0)
  const weighted = open.reduce((sum, item) => sum + (item.value * item.probability) / 100, 0)
  const wonValue = won.reduce((sum, item) => sum + item.value, 0)
  const closed = won.length + lost.length
  return {
    openValue,
    weighted,
    wonValue,
    winRate: closed ? Math.round((won.length / closed) * 100) : 0,
    openCount: open.length,
  }
}

export const financeMetrics = (transactions: Transaction[]) => {
  const income = transactions
    .filter((item) => item.type === 'income')
    .reduce((sum, item) => sum + item.amount, 0)
  const expenses = transactions
    .filter((item) => item.type === 'expense')
    .reduce((sum, item) => sum + item.amount, 0)
  const balance = income - expenses
  const savingsRate = income ? Math.max(0, Math.round((balance / income) * 100)) : 0
  return { income, expenses, balance, savingsRate }
}

export const monthlyCashflow = (transactions: Transaction[]): [string, number][] => {
  const buckets = new Map<string, number>()
  for (const item of transactions) {
    const key = item.date.slice(0, 7)
    const delta = item.type === 'income' ? item.amount : -item.amount
    buckets.set(key, (buckets.get(key) ?? 0) + delta)
  }
  return [...buckets.entries()].sort(([a], [b]) => a.localeCompare(b)).slice(-8)
}

export const categoryTotals = (transactions: Transaction[]): [string, number][] => {
  const buckets = new Map<string, number>()
  for (const item of transactions) {
    if (item.type !== 'expense') continue
    buckets.set(item.category, (buckets.get(item.category) ?? 0) + item.amount)
  }
  return [...buckets.entries()].sort((a, b) => b[1] - a[1])
}

export const bytes = (size: number): string => {
  if (size < 1024) return `${size} B`
  if (size < 1_048_576) return `${(size / 1024).toFixed(1)} KB`
  return `${(size / 1_048_576).toFixed(1)} MB`
}

export const initials = (name: string): string =>
  name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? '')
    .join('')

export const passwordStrength = (value: string): 'weak' | 'medium' | 'strong' => {
  let score = 0
  if (value.length >= 12) score++
  if (value.length >= 16) score++
  if (/[A-Z]/.test(value)) score++
  if (/[a-z]/.test(value)) score++
  if (/\d/.test(value)) score++
  if (/[^A-Za-z0-9]/.test(value)) score++
  return score <= 2 ? 'weak' : score <= 4 ? 'medium' : 'strong'
}

export const matches = (query: string, ...values: (string | null | undefined)[]): boolean => {
  const needle = query.trim().toLocaleLowerCase()
  if (!needle) return true
  return values.some((value) => value?.toLocaleLowerCase().includes(needle))
}
