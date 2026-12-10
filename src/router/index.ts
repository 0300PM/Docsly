import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'

const routes: RouteRecordRaw[] = [
  { path: '/', name: 'dashboard', component: () => import('@/views/DashboardView.vue') },
  { path: '/notatki', name: 'notes', component: () => import('@/views/NotesView.vue') },
  { path: '/dokumenty', name: 'documents', component: () => import('@/views/DocumentsView.vue') },
  { path: '/asystent', name: 'chat', component: () => import('@/views/ChatView.vue') },
  { path: '/sandbox', name: 'sandbox', component: () => import('@/views/SandboxView.vue') },
  { path: '/zadania', name: 'tasks', component: () => import('@/views/TasksView.vue') },
  { path: '/kontakty', name: 'crm', component: () => import('@/views/CrmView.vue') },
  { path: '/pipeline', name: 'pipeline', component: () => import('@/views/PipelineView.vue') },
  { path: '/finanse', name: 'finance', component: () => import('@/views/FinanceView.vue') },
  { path: '/sejf', name: 'vault', component: () => import('@/views/VaultView.vue') },
  { path: '/skrzynka', name: 'inbox', component: () => import('@/views/InboxView.vue') },
  { path: '/aktywnosc', name: 'activity', component: () => import('@/views/ActivityView.vue') },
  { path: '/ustawienia', name: 'settings', component: () => import('@/views/SettingsView.vue') },
  { path: '/:pathMatch(.*)*', name: 'not-found', component: () => import('@/views/NotFoundView.vue') },
]

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

router.afterEach((to) => {
  const titles: Record<string, string> = {
    dashboard: 'Pulpit',
    notes: 'Notatki',
    documents: 'Dokumenty',
    chat: 'Asystent',
    sandbox: 'Sandbox',
    tasks: 'Zadania',
    crm: 'Kontakty',
    pipeline: 'Pipeline',
    finance: 'Finanse',
    vault: 'Sejf',
    inbox: 'Skrzynka',
    activity: 'Aktywność',
    settings: 'Ustawienia',
    'not-found': 'Nie znaleziono',
  }
  const label = titles[String(to.name)] ?? 'Docsly'
  document.title = `${label} · Docsly`
})

export default router
