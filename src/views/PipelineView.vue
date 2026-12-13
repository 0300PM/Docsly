<script setup lang="ts">
import { computed, ref } from 'vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppField from '@/components/ui/AppField.vue'
import AppModal from '@/components/ui/AppModal.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import StatCard from '@/components/ui/StatCard.vue'
import { BarChart3, Plus, Trash } from '@/components/ui/icon-registry'
import { PIPELINE_STAGES, STAGE_PROBABILITY } from '@/domain/labels'
import { formatDate, money, pipelineTotals } from '@/domain/metrics'
import type { PipelineItem, PipelineStageId } from '@/domain/models'
import { useSettingsStore } from '@/stores/settings'
import { useWorkspaceStore } from '@/stores/workspace'

const workspace = useWorkspaceStore()
const settings = useSettingsStore()

const creating = ref(false)
const dragging = ref<string | null>(null)
const form = ref({
  title: '',
  value: '',
  stage: 'discovery' as PipelineStageId,
  contactId: '',
  expectedCloseDate: '',
  notes: '',
})

const locale = computed(() => settings.settings.locale)
const currency = computed(() => settings.settings.currency)
const totals = computed(() => pipelineTotals(workspace.data.pipeline))

const column = (stage: PipelineStageId) =>
  workspace.data.pipeline.filter((item) => item.stage === stage)

const columnValue = (stage: PipelineStageId) =>
  column(stage).reduce((sum, item) => sum + item.value, 0)

const createItem = () => {
  const title = form.value.title.trim()
  if (!title) return
  workspace.add('pipeline', {
    title,
    value: Number(form.value.value) || 0,
    stage: form.value.stage,
    probability: STAGE_PROBABILITY[form.value.stage],
    contactId: form.value.contactId || null,
    expectedCloseDate: form.value.expectedCloseDate
      ? new Date(form.value.expectedCloseDate).toISOString()
      : '',
    notes: form.value.notes.trim(),
  } as unknown as Omit<PipelineItem, 'id' | 'createdAt' | 'updatedAt'>)
  workspace.log('note', 'Dodano szansę sprzedaży', title)
  creating.value = false
  form.value = {
    title: '',
    value: '',
    stage: 'discovery',
    contactId: '',
    expectedCloseDate: '',
    notes: '',
  }
}

const move = (itemId: string, stage: PipelineStageId) => {
  workspace.update('pipeline', itemId, { stage, probability: STAGE_PROBABILITY[stage] })
  dragging.value = null
}

const contactName = (contactId: string | null) =>
  workspace.data.contacts.find((contact) => contact.id === contactId)?.name ?? ''

const onDragStart = (event: DragEvent, itemId: string) => {
  event.dataTransfer?.setData('text/plain', itemId)
  if (event.dataTransfer) event.dataTransfer.effectAllowed = 'move'
  dragging.value = itemId
}

const onDrop = (event: DragEvent, stage: PipelineStageId) => {
  const itemId = event.dataTransfer?.getData('text/plain') || dragging.value
  if (itemId) move(itemId, stage)
}
</script>

<template>
  <div class="mx-auto flex w-full max-w-[1400px] flex-col gap-3 p-3 sm:p-4">
    <div class="flex flex-wrap items-center gap-2">
      <div class="grid flex-1 grid-cols-2 gap-3 lg:grid-cols-4">
        <StatCard
          label="Otwarte"
          :value="money(totals.openValue, currency, locale)"
          :delta="`${totals.openCount} szans`"
        />
        <StatCard
          label="Ważone"
          :value="money(totals.weighted, currency, locale)"
          delta="prognoza"
          tone="accent"
        />
        <StatCard label="Wygrane" :value="money(totals.wonValue, currency, locale)" />
        <StatCard label="Skuteczność" :value="`${totals.winRate}%`" delta="zamknięte szanse" />
      </div>
      <AppButton
        variant="primary"
        size="sm"
        :icon="Plus"
        class="self-start"
        @click="creating = true"
        >Szansa</AppButton
      >
    </div>

    <div class="grid min-h-0 gap-2 overflow-x-auto pb-2 lg:grid-cols-5">
      <section
        v-for="stage in PIPELINE_STAGES"
        :key="stage.id"
        class="flex min-h-[320px] flex-col rounded-md border border-[var(--app-line)] bg-[var(--app-surface)]"
        :aria-label="`Etap ${stage.label}`"
        @dragover.prevent
        @drop="onDrop($event, stage.id)"
      >
        <header
          class="flex items-center justify-between gap-2 border-b border-[var(--app-line)] px-3 py-2"
        >
          <h2 class="text-[12px] font-medium">{{ stage.label }}</h2>
          <span class="mono text-[11px] text-[var(--app-muted)]">{{
            money(columnValue(stage.id), currency, locale)
          }}</span>
        </header>

        <ul class="flex flex-1 flex-col gap-1.5 p-1.5">
          <li
            v-for="item in column(stage.id)"
            :key="item.id"
            draggable="true"
            class="group cursor-grab rounded-sm border border-[var(--app-line)] bg-[var(--app-bg)] p-2 active:cursor-grabbing"
            @dragstart="onDragStart($event, item.id)"
          >
            <div class="flex items-start justify-between gap-1.5">
              <p class="text-[12px] leading-snug">{{ item.title }}</p>
              <button
                type="button"
                class="focus-ring grid h-8 w-8 shrink-0 place-items-center rounded-sm text-[var(--app-muted)] hover:text-[var(--color-danger)]"
                :aria-label="`Usuń szansę ${item.title}`"
                @click="workspace.remove('pipeline', item.id)"
              >
                <Trash :size="11" aria-hidden="true" />
              </button>
            </div>
            <p class="mono mt-1 text-[11px] text-[var(--app-dim)]">
              {{ money(item.value, currency, locale) }}
            </p>
            <p class="truncate text-[11px] text-[var(--app-muted)]">
              {{ contactName(item.contactId) || 'Brak kontaktu' }}
              <span v-if="item.expectedCloseDate">
                · {{ formatDate(item.expectedCloseDate, locale) }}</span
              >
            </p>
            <div class="mt-1.5 flex flex-wrap gap-1">
              <button
                v-for="target in PIPELINE_STAGES.filter((entry) => entry.id !== stage.id)"
                :key="target.id"
                type="button"
                class="focus-ring rounded-xs border border-[var(--app-line)] px-1.5 py-1 text-[11px] text-[var(--app-muted)] hover:border-[var(--color-accent)] hover:text-[var(--color-accent)]"
                :aria-label="`Przenieś ${item.title} do etapu ${target.label}`"
                @click="move(item.id, target.id)"
              >
                {{ target.label }}
              </button>
            </div>
          </li>
          <li
            v-if="!column(stage.id).length"
            class="grid flex-1 place-items-center py-6 text-[11px] text-[var(--app-muted)]"
          >
            Przeciągnij tutaj
          </li>
        </ul>
      </section>
    </div>

    <div
      v-if="!workspace.data.pipeline.length"
      class="rounded-md border border-[var(--app-line)] bg-[var(--app-surface)]"
    >
      <EmptyState
        title="Pipeline jest pusty"
        description="Dodaj szansę sprzedaży lub projekt, aby śledzić etapy i wartość ważoną."
        :icon="BarChart3"
        action-label="Dodaj szansę"
        @action="creating = true"
      />
    </div>

    <AppModal :open="creating" title="Nowa szansa" @close="creating = false">
      <form class="flex flex-col gap-3" @submit.prevent="createItem">
        <AppField
          v-model="form.title"
          label="Nazwa"
          placeholder="np. Wdrożenie Docsly w firmie"
          required
        />
        <div class="grid grid-cols-2 gap-3">
          <AppField v-model="form.value" label="Wartość" type="number" min="0" />
          <div>
            <label class="label" for="pipeline-stage">Etap</label>
            <select id="pipeline-stage" v-model="form.stage" class="field">
              <option v-for="stage in PIPELINE_STAGES" :key="stage.id" :value="stage.id">
                {{ stage.label }}
              </option>
            </select>
          </div>
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="label" for="pipeline-contact">Kontakt</label>
            <select id="pipeline-contact" v-model="form.contactId" class="field">
              <option value="">Brak</option>
              <option
                v-for="contact in workspace.data.contacts"
                :key="contact.id"
                :value="contact.id"
              >
                {{ contact.name }}
              </option>
            </select>
          </div>
          <AppField v-model="form.expectedCloseDate" label="Przewidywane zamknięcie" type="date" />
        </div>
        <AppField v-model="form.notes" label="Notatki" :rows="3" />
        <div class="flex justify-end gap-2 pt-1">
          <AppButton @click="creating = false">Anuluj</AppButton>
          <AppButton variant="primary" type="submit">Dodaj</AppButton>
        </div>
      </form>
    </AppModal>
  </div>
</template>
