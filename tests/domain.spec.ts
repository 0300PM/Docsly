import { describe, expect, it } from 'vitest'
import {
  financeMetrics,
  isOverdue,
  matches,
  monthlyCashflow,
  passwordStrength,
  pipelineTotals,
  sortTasks,
  taskCompletion,
} from '@/domain/metrics'
import { emptyData, id, now } from '@/domain/models'
import type { PipelineItem, TaskItem, Transaction } from '@/domain/models'

const task = (patch: Partial<TaskItem>): TaskItem => ({
  id: id(),
  title: 'Zadanie',
  description: '',
  priority: 'medium',
  status: 'pending',
  tags: [],
  dueDate: null,
  createdAt: now(),
  updatedAt: now(),
  ...patch,
})

const deal = (patch: Partial<PipelineItem>): PipelineItem => ({
  id: id(),
  title: 'Szansa',
  value: 1000,
  stage: 'discovery',
  probability: 15,
  contactId: null,
  expectedCloseDate: '',
  notes: '',
  ...patch,
})

const transaction = (patch: Partial<Transaction>): Transaction => ({
  id: id(),
  date: '2026-01-10',
  type: 'expense',
  account: 'Firmowe',
  category: 'Hosting',
  amount: 100,
  note: '',
  ...patch,
})

describe('emptyData', () => {
  it('zwraca niezależne kopie kolekcji', () => {
    const first = emptyData()
    const second = emptyData()
    first.notes.push({ id: 'x', title: '', body: '', tags: [], pinned: false, folder: '', createdAt: '', updatedAt: '' })
    expect(second.notes).toHaveLength(0)
  })
})

describe('sortTasks', () => {
  it('stawia krytyczne i zaległe zadania wyżej', () => {
    const overdue = task({ title: 'Zaległe', dueDate: '2020-01-01T00:00:00.000Z', priority: 'low' })
    const critical = task({ title: 'Krytyczne', priority: 'critical' })
    const low = task({ title: 'Niskie', priority: 'low' })
    const sorted = sortTasks([low, critical, overdue])
    expect(sorted[0].title).toBe('Zaległe')
    expect(sorted[2].title).toBe('Niskie')
  })

  it('przenosi ukończone zadania na koniec', () => {
    const done = task({ title: 'Gotowe', status: 'completed', priority: 'critical' })
    const open = task({ title: 'Otwarte', priority: 'low' })
    expect(sortTasks([done, open])[0].title).toBe('Otwarte')
  })
})

describe('isOverdue', () => {
  it('pomija zadania ukończone', () => {
    expect(isOverdue(task({ status: 'completed', dueDate: '2020-01-01T00:00:00.000Z' }))).toBe(false)
  })
})

describe('taskCompletion', () => {
  it('liczy procent ukończenia', () => {
    expect(taskCompletion([task({ status: 'completed' }), task({})])).toBe(50)
    expect(taskCompletion([])).toBe(0)
  })
})

describe('pipelineTotals', () => {
  it('waży wartość prawdopodobieństwem', () => {
    const totals = pipelineTotals([
      deal({ value: 1000, stage: 'proposal', probability: 40 }),
      deal({ value: 500, stage: 'won', probability: 100 }),
      deal({ value: 200, stage: 'lost', probability: 0 }),
    ])
    expect(totals.openValue).toBe(1000)
    expect(totals.weighted).toBe(400)
    expect(totals.wonValue).toBe(500)
    expect(totals.winRate).toBe(50)
  })
})

describe('financeMetrics', () => {
  it('wylicza saldo i stopę oszczędności', () => {
    const metrics = financeMetrics([
      transaction({ type: 'income', amount: 5000 }),
      transaction({ type: 'expense', amount: 1000 }),
    ])
    expect(metrics.balance).toBe(4000)
    expect(metrics.savingsRate).toBe(80)
  })
})

describe('monthlyCashflow', () => {
  it('grupuje po miesiącu', () => {
    const flow = monthlyCashflow([
      transaction({ date: '2026-01-05', type: 'income', amount: 300 }),
      transaction({ date: '2026-01-20', amount: 100 }),
    ])
    expect(flow).toEqual([['2026-01', 200]])
  })
})

describe('passwordStrength', () => {
  it('rozróżnia poziomy', () => {
    expect(passwordStrength('abc')).toBe('weak')
    expect(passwordStrength('Abcdefgh1234')).toBe('medium')
    expect(passwordStrength('Abcdefgh1234!xyz')).toBe('strong')
  })
})

describe('matches', () => {
  it('ignoruje wielkość liter i puste zapytania', () => {
    expect(matches('DOCS', 'Docsly', null)).toBe(true)
    expect(matches('', 'cokolwiek')).toBe(true)
    expect(matches('brak', 'Docsly')).toBe(false)
  })
})
