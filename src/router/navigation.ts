import type { Component } from 'vue'
import {
  Activity,
  BarChart3,
  Bot,
  Building2,
  CheckSquare,
  Code2,
  FileText,
  Inbox,
  KeyRound,
  LayoutDashboard,
  Notebook,
  Wallet,
} from '@/components/ui/icon-registry'

export interface NavItem {
  name: string
  path: string
  label: string
  group: 'Praca' | 'Dane' | 'System'
  icon: Component
  shortcut?: string
  description: string
}

export const NAV_ITEMS: NavItem[] = [
  {
    name: 'dashboard',
    path: '/',
    label: 'Pulpit',
    group: 'Praca',
    icon: LayoutDashboard,
    shortcut: 'g d',
    description: 'Przegląd dnia, zaległe zadania i aktywność',
  },
  {
    name: 'notes',
    path: '/notatki',
    label: 'Notatki',
    group: 'Praca',
    icon: Notebook,
    shortcut: 'g n',
    description: 'Szybkie notatki, tagi i foldery',
  },
  {
    name: 'documents',
    path: '/dokumenty',
    label: 'Dokumenty',
    group: 'Praca',
    icon: FileText,
    shortcut: 'g o',
    description: 'Dokumenty, arkusze, tablice i specyfikacje',
  },
  {
    name: 'chat',
    path: '/asystent',
    label: 'Asystent',
    group: 'Praca',
    icon: Bot,
    shortcut: 'g a',
    description: 'Rozmowy z modelem w kontekście przestrzeni',
  },
  {
    name: 'sandbox',
    path: '/sandbox',
    label: 'Sandbox',
    group: 'Praca',
    icon: Code2,
    shortcut: 'g s',
    description: 'Uruchamianie kodu w dziewięciu językach',
  },
  {
    name: 'tasks',
    path: '/zadania',
    label: 'Zadania',
    group: 'Praca',
    icon: CheckSquare,
    shortcut: 'g z',
    description: 'Priorytety, terminy i statusy',
  },
  {
    name: 'crm',
    path: '/kontakty',
    label: 'Kontakty',
    group: 'Dane',
    icon: Building2,
    shortcut: 'g k',
    description: 'Kontakty i organizacje',
  },
  {
    name: 'pipeline',
    path: '/pipeline',
    label: 'Pipeline',
    group: 'Dane',
    icon: BarChart3,
    shortcut: 'g p',
    description: 'Etapy sprzedaży i wartość ważona',
  },
  {
    name: 'finance',
    path: '/finanse',
    label: 'Finanse',
    group: 'Dane',
    icon: Wallet,
    shortcut: 'g f',
    description: 'Przychody, koszty i przepływy',
  },
  {
    name: 'vault',
    path: '/sejf',
    label: 'Sejf',
    group: 'Dane',
    icon: KeyRound,
    shortcut: 'g w',
    description: 'Dane dostępowe w jednym miejscu',
  },
  {
    name: 'inbox',
    path: '/skrzynka',
    label: 'Skrzynka',
    group: 'Dane',
    icon: Inbox,
    shortcut: 'g i',
    description: 'Wiadomości i sprawy do obsługi',
  },
  {
    name: 'activity',
    path: '/aktywnosc',
    label: 'Aktywność',
    group: 'System',
    icon: Activity,
    shortcut: 'g y',
    description: 'Historia zdarzeń w przestrzeni',
  },
]

export const NAV_GROUPS = ['Praca', 'Dane', 'System'] as const
