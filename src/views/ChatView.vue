<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, useId, watch } from 'vue'
import AppButton from '@/components/ui/AppButton.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import { Bot, Plus, Send, Stop, Trash } from '@/components/ui/icon-registry'
import { ASSISTANT_MODEL } from '@/domain/collections'
import { formatDateTime, relativeTime } from '@/domain/metrics'
import type { AssistantStatus, ChatMessage } from '@/domain/models'
import { useSettingsStore } from '@/stores/settings'
import { useUiStore } from '@/stores/ui'
import { useWorkspaceStore } from '@/stores/workspace'

const workspace = useWorkspaceStore()
const settings = useSettingsStore()
const ui = useUiStore()

const prompt = ref('')
const activeThreadId = ref<string | null>(null)
const streaming = ref(false)
const assistant = ref<AssistantStatus | null>(null)
const scroller = ref<HTMLElement | null>(null)
const promptId = useId()
let controller: AbortController | null = null

const threads = computed(() =>
  [...workspace.data.threads].sort((a, b) => b.updatedAt.localeCompare(a.updatedAt)),
)

const activeThread = computed(
  () =>
    threads.value.find((thread) => thread.id === activeThreadId.value) ?? threads.value[0] ?? null,
)

const messages = computed<ChatMessage[]>(() => {
  const threadId = activeThread.value?.id
  if (!threadId) return []
  return workspace.data.messages
    .filter((message) => message.threadId === threadId)
    .sort((a, b) => a.createdAt.localeCompare(b.createdAt))
})

const createThread = () => {
  const thread = workspace.add('threads', { title: 'Nowa rozmowa', model: ASSISTANT_MODEL })
  activeThreadId.value = thread.id
}

const removeThread = (threadId: string) => {
  workspace.replace(
    'messages',
    workspace.data.messages.filter((message) => message.threadId !== threadId),
  )
  workspace.remove('threads', threadId)
  if (activeThreadId.value === threadId) activeThreadId.value = null
}

const scrollToEnd = async () => {
  await nextTick()
  if (scroller.value) scroller.value.scrollTop = scroller.value.scrollHeight
}

watch(messages, scrollToEnd, { deep: true })

const send = async () => {
  const value = prompt.value.trim()
  if (!value || streaming.value) return
  if (!activeThread.value) createThread()
  const threadId = activeThread.value?.id
  if (!threadId) return

  prompt.value = ''
  streaming.value = true
  controller = new AbortController()
  try {
    await workspace.streamChat(threadId, value, controller.signal)
  } finally {
    streaming.value = false
    controller = null
    await scrollToEnd()
  }
}

const stop = () => {
  controller?.abort()
  streaming.value = false
  ui.notify('Zatrzymano generowanie')
}

const labelFor = (message: ChatMessage) => (message.role === 'user' ? 'Ty' : 'Asystent')

const statusLine = computed(() => {
  if (workspace.repository.mode !== 'api') return 'Tryb lokalny · odpowiedź demonstracyjna'
  if (!assistant.value) return 'Tryb API · sprawdzanie modelu…'
  const { provider, model, configured } = assistant.value
  return configured
    ? `Tryb API · ${provider} · ${model}`
    : `Tryb API · ${provider} · brak klucza API, odpowiedzi demonstracyjne`
})

onMounted(async () => {
  assistant.value = await workspace.loadAssistantStatus()
})

onBeforeUnmount(() => controller?.abort())
</script>

<template>
  <div class="flex h-[calc(100dvh-3rem)] min-h-0">
    <aside
      class="hidden w-[240px] shrink-0 flex-col border-r border-[var(--app-line)] md:flex"
      aria-label="Rozmowy"
    >
      <div class="border-b border-[var(--app-line)] p-2">
        <AppButton block size="sm" :icon="Plus" @click="createThread">Nowa rozmowa</AppButton>
      </div>
      <ul class="min-h-0 flex-1 overflow-y-auto p-1.5">
        <li v-for="thread in threads" :key="thread.id" class="group flex items-center gap-1">
          <button
            type="button"
            class="focus-ring min-w-0 flex-1 rounded-sm px-2 py-1.5 text-left text-[12.5px]"
            :class="
              activeThread?.id === thread.id
                ? 'bg-[var(--app-raised)] text-[var(--app-ink)]'
                : 'text-[var(--app-dim)] hover:bg-[var(--app-surface)]'
            "
            :aria-current="activeThread?.id === thread.id ? 'true' : undefined"
            @click="activeThreadId = thread.id"
          >
            <span class="block truncate">{{ thread.title }}</span>
            <span class="mono block text-[11px] text-[var(--app-muted)]">
              {{ relativeTime(thread.updatedAt, settings.settings.locale) }}
            </span>
          </button>
          <button
            type="button"
            class="focus-ring grid h-8 w-8 shrink-0 place-items-center rounded-sm text-[var(--app-muted)] hover:text-[var(--color-danger)]"
            :aria-label="`Usuń rozmowę ${thread.title}`"
            @click="removeThread(thread.id)"
          >
            <Trash :size="12" aria-hidden="true" />
          </button>
        </li>
        <li v-if="!threads.length" class="px-2 py-4 text-[12px] text-[var(--app-muted)]">
          Brak rozmów. Zacznij od „Nowa rozmowa”.
        </li>
      </ul>
    </aside>

    <section class="flex min-w-0 flex-1 flex-col" aria-label="Rozmowa z asystentem">
      <div ref="scroller" class="min-h-0 flex-1 overflow-y-auto">
        <div v-if="!messages.length" class="grid h-full place-items-center p-6">
          <EmptyState
            title="Asystent Docsly"
            description="Zadaj pytanie o notatki, dokumenty, kontakty lub kod. Odpowiedź jest strumieniowana."
            :icon="Bot"
            action-label="Zacznij nową rozmowę"
            @action="createThread"
          />
        </div>
        <ul v-else class="mx-auto flex w-full max-w-3xl flex-col gap-4 p-4">
          <li v-for="message in messages" :key="message.id" class="flex flex-col gap-1">
            <div class="flex items-center gap-2 text-[11.5px] text-[var(--app-muted)]">
              <span class="font-medium text-[var(--app-dim)]">{{ labelFor(message) }}</span>
              <span class="mono">{{
                formatDateTime(message.createdAt, settings.settings.locale)
              }}</span>
            </div>
            <p
              class="rounded-md border px-3 py-2 text-[13px] leading-relaxed whitespace-pre-wrap"
              :class="
                message.role === 'user'
                  ? 'border-[var(--app-line-strong)] bg-[var(--app-raised)]'
                  : 'border-[var(--app-line)] bg-[var(--app-surface)]'
              "
            >
              {{ message.content || (streaming ? '…' : '') }}
            </p>
          </li>
        </ul>
      </div>

      <form class="border-t border-[var(--app-line)] p-2.5" @submit.prevent="send">
        <div class="mx-auto flex w-full max-w-3xl items-end gap-2">
          <label class="sr-only" :for="promptId">Wiadomość do asystenta</label>
          <textarea
            :id="promptId"
            v-model="prompt"
            rows="1"
            class="field max-h-40 min-h-10 flex-1 resize-none py-2"
            placeholder="Zapytaj o cokolwiek w przestrzeni…"
            @keydown.enter.exact.prevent="send"
          />
          <AppButton v-if="streaming" variant="secondary" :icon="Stop" @click="stop"
            >Stop</AppButton
          >
          <AppButton v-else variant="primary" type="submit" :icon="Send" :disabled="!prompt.trim()">
            Wyślij
          </AppButton>
        </div>
        <p class="mx-auto mt-1.5 max-w-3xl text-[11px] text-[var(--app-muted)]">
          {{ statusLine }}
        </p>
      </form>
    </section>
  </div>
</template>
