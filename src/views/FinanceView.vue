<script setup lang="ts">
import { computed, ref } from 'vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppField from '@/components/ui/AppField.vue'
import AppModal from '@/components/ui/AppModal.vue'
import AppPanel from '@/components/ui/AppPanel.vue'
import Badge from '@/components/ui/Badge.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import StatCard from '@/components/ui/StatCard.vue'
import { Plus, Trash, Wallet } from '@/components/ui/icon-registry'
import { categoryTotals, financeMetrics, formatDate, money, monthlyCashflow } from '@/domain/metrics'
import type { Transaction, TransactionType } from '@/domain/models'
import { useSettingsStore } from '@/stores/settings'
import { useWorkspaceStore } from '@/stores/workspace'

const workspace = useWorkspaceStore()
const settings = useSettingsStore()

const creating = ref(false)
const form = ref({
  type: 'expense' as TransactionType,
  category: '',
  account: 'Firmowe',
  amount: '',
  date: new Date().toISOString().slice(0, 10),
  note: '',
})

const locale = computed(() => settings.settings.locale)
const currency = computed(() => settings.settings.currency)
const metrics = computed(() => financeMetrics(workspace.data.transactions))
const cashflow = computed(() => monthlyCashflow(workspace.data.transactions))
const categories = computed(() => categoryTotals(workspace.data.transactions))
const maxFlow = computed(() => Math.max(1, ...cashflow.value.map(([, value]) => Math.abs(value))))
const maxCategory = computed(() => Math.max(1, ...categories.value.map(([, value]) => value)))

const transactions = computed(() =>
  [...workspace.data.transactions].sort((a, b) => b.date.localeCompare(a.date)).slice(0, 40),
)

const createTransaction = () => {
  const amount = Number(form.value.amount)
  if (!amount || amount <= 0) return
  workspace.add('transactions', {
    type: form.value.type,
    category: form.value.category.trim() || 'Inne',
    account: form.value.account.trim() || 'Firmowe',
    amount,
    date: form.value.date,
    note: form.value.note.trim(),
  } as unknown as Omit<Transaction, 'id' | 'createdAt' | 'updatedAt'>)
  workspace.log('note', form.value.type === 'income' ? 'Przychód' : 'Wydatek', `${amount} ${currency.value}`)
  creating.value = false
  form.value = {
    type: 'expense',
    category: '',
    account: 'Firmowe',
    amount: '',
    date: new Date().toISOString().slice(0, 10),
    note: '',
  }
}
</script>

<template>
  <div class="mx-auto flex w-full max-w-6xl flex-col gap-3 p-3 sm:p-4">
    <div class="flex flex-wrap items-center gap-2">
      <div class="grid flex-1 grid-cols-2 gap-3 lg:grid-cols-4">
        <StatCard label="Przychody" :value="money(metrics.income, currency, locale)" tone="accent" />
        <StatCard label="Wydatki" :value="money(metrics.expenses, currency, locale)" />
        <StatCard label="Saldo" :value="money(metrics.balance, currency, locale)" :tone="metrics.balance >= 0 ? 'accent' : 'danger'" />
        <StatCard label="Oszczędności" :value="`${metrics.savingsRate}%`" delta="udział w przychodach" />
      </div>
      <AppButton variant="primary" size="sm" :icon="Plus" class="self-start" @click="creating = true">Transakcja</AppButton>
    </div>

    <div class="grid gap-3 lg:grid-cols-2">
      <AppPanel title="Przepływy miesięczne" description="Ostatnie osiem miesięcy">
        <div v-if="cashflow.length" class="flex h-40 items-end gap-2">
          <div v-for="[month, value] in cashflow" :key="month" class="flex min-w-0 flex-1 flex-col items-center gap-1">
            <div class="flex h-32 w-full items-end">
              <div
                class="w-full rounded-xs transition-[height] duration-500"
                :class="value >= 0 ? 'bg-[var(--color-accent)]' : 'bg-[var(--color-danger)]'"
                :style="{ height: `${Math.max(4, (Math.abs(value) / maxFlow) * 100)}%` }"
                :title="money(value, currency, locale)"
              />
            </div>
            <span class="mono text-[9.5px] text-[var(--app-muted)]">{{ month.slice(2) }}</span>
          </div>
        </div>
        <EmptyState v-else title="Brak danych" description="Dodaj transakcje, aby zobaczyć przepływy." :icon="Wallet" />
      </AppPanel>

      <AppPanel title="Wydatki według kategorii" description="Udział w kosztach">
        <ul v-if="categories.length" class="flex flex-col gap-2">
          <li v-for="[category, value] in categories" :key="category" class="flex items-center gap-2">
            <span class="w-28 shrink-0 truncate text-[11.5px] text-[var(--app-dim)]">{{ category }}</span>
            <div class="h-1.5 flex-1 overflow-hidden rounded-full bg-[var(--app-line)]">
              <div class="h-full rounded-full bg-[var(--app-dim)]" :style="{ width: `${(value / maxCategory) * 100}%` }" />
            </div>
            <span class="mono w-24 shrink-0 text-right text-[10.5px] text-[var(--app-muted)]">{{ money(value, currency, locale) }}</span>
          </li>
        </ul>
        <EmptyState v-else title="Brak wydatków" :icon="Wallet" />
      </AppPanel>
    </div>

    <div class="overflow-hidden rounded-md border border-[var(--app-line)] bg-[var(--app-surface)]">
      <table v-if="transactions.length" class="w-full text-left text-[12px]">
        <thead class="border-b border-[var(--app-line)] text-[10.5px] tracking-[0.08em] text-[var(--app-muted)] uppercase">
          <tr>
            <th class="px-3 py-2 font-medium">Data</th>
            <th class="px-3 py-2 font-medium">Kategoria</th>
            <th class="hidden px-3 py-2 font-medium sm:table-cell">Konto</th>
            <th class="px-3 py-2 font-medium">Typ</th>
            <th class="px-3 py-2 text-right font-medium">Kwota</th>
            <th class="px-3 py-2" />
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in transactions" :key="item.id" class="group border-b border-[var(--app-line)] last:border-0 hover:bg-[var(--app-raised)]">
            <td class="mono px-3 py-1.5 text-[11px] text-[var(--app-muted)]">{{ formatDate(item.date, locale) }}</td>
            <td class="px-3 py-1.5">
              {{ item.category }}
              <span v-if="item.note" class="block truncate text-[10.5px] text-[var(--app-muted)]">{{ item.note }}</span>
            </td>
            <td class="hidden px-3 py-1.5 text-[var(--app-dim)] sm:table-cell">{{ item.account }}</td>
            <td class="px-3 py-1.5">
              <Badge :label="item.type === 'income' ? 'Przychód' : 'Wydatek'" :tone="item.type === 'income' ? 'accent' : 'neutral'" />
            </td>
            <td class="mono px-3 py-1.5 text-right" :class="item.type === 'income' ? 'text-[var(--color-accent)]' : ''">
              {{ item.type === 'income' ? '+' : '−' }}{{ money(item.amount, currency, locale) }}
            </td>
            <td class="px-3 py-1.5 text-right">
              <button
                type="button"
                class="focus-ring grid h-6 w-6 place-items-center rounded-sm text-[var(--app-muted)] opacity-0 group-hover:opacity-100 hover:text-[var(--color-danger)]"
                aria-label="Usuń transakcję"
                @click="workspace.remove('transactions', item.id)"
              >
                <Trash :size="12" />
              </button>
            </td>
          </tr>
        </tbody>
      </table>
      <EmptyState v-else title="Brak transakcji" description="Zacznij od pierwszej transakcji, aby zobaczyć metryki." :icon="Wallet" action-label="Dodaj transakcję" @action="creating = true" />
    </div>

    <AppModal :open="creating" title="Nowa transakcja" @close="creating = false">
      <form class="flex flex-col gap-3" @submit.prevent="createTransaction">
        <div class="grid grid-cols-2 gap-1.5">
          <button
            v-for="option in ['expense', 'income'] as TransactionType[]"
            :key="option"
            type="button"
            class="focus-ring rounded-sm border px-2 py-1.5 text-[12px]"
            :class="
              form.type === option
                ? 'border-[var(--color-accent)] text-[var(--color-accent)]'
                : 'border-[var(--app-line-strong)] text-[var(--app-dim)]'
            "
            :aria-pressed="form.type === option"
            @click="form.type = option"
          >
            {{ option === 'expense' ? 'Wydatek' : 'Przychód' }}
          </button>
        </div>
        <div class="grid grid-cols-2 gap-3">
          <AppField v-model="form.amount" label="Kwota" type="number" min="0" step="0.01" required />
          <AppField v-model="form.date" label="Data" type="date" required />
        </div>
        <div class="grid grid-cols-2 gap-3">
          <AppField v-model="form.category" label="Kategoria" placeholder="Hosting" />
          <AppField v-model="form.account" label="Konto" placeholder="Firmowe" />
        </div>
        <AppField v-model="form.note" label="Notatka" :rows="2" />
        <div class="flex justify-end gap-2 pt-1">
          <AppButton @click="creating = false">Anuluj</AppButton>
          <AppButton variant="primary" type="submit">Dodaj</AppButton>
        </div>
      </form>
    </AppModal>
  </div>
</template>
