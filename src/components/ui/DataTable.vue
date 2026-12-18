<script setup lang="ts" generic="T extends { id: string }">
import { computed, ref } from 'vue'
import EmptyState from './EmptyState.vue'

export interface Column {
  key: string
  label: string
  align?: 'left' | 'right'
  width?: string
  mono?: boolean
  hideBelow?: 'sm' | 'md' | 'lg'
}

const props = withDefaults(
  defineProps<{
    rows: T[]
    columns: Column[]
    rowKey?: (row: T) => string
    selectable?: boolean
    emptyTitle?: string
    emptyDescription?: string
    selected?: string[]
    dense?: boolean
  }>(),
  {
    rowKey: undefined,
    selectable: false,
    emptyTitle: 'Brak danych',
    emptyDescription: '',
    selected: () => [],
    dense: false,
  },
)

const emit = defineEmits<{
  'update:selected': [ids: string[]]
  rowClick: [row: T]
}>()

const keyOf = (row: T) => (props.rowKey ? props.rowKey(row) : row.id)
const sortKey = ref('')
const sortDir = ref<'asc' | 'desc'>('asc')

const value = (row: T, column: Column) => (row as Record<string, unknown>)[column.key] ?? ''

const text = (row: T, column: Column) => {
  const raw = value(row, column)
  if (Array.isArray(raw)) return raw.join(', ')
  return String(raw)
}

const toggleSort = (column: Column) => {
  if (sortKey.value === column.key) sortDir.value = sortDir.value === 'asc' ? 'desc' : 'asc'
  else {
    sortKey.value = column.key
    sortDir.value = 'asc'
  }
}

const sorted = computed(() => {
  if (!sortKey.value) return props.rows
  const column = props.columns.find((item) => item.key === sortKey.value)
  if (!column) return props.rows
  const factor = sortDir.value === 'asc' ? 1 : -1
  return [...props.rows].sort((a, b) => text(a, column).localeCompare(text(b, column)) * factor)
})

const allSelected = computed(
  () => props.rows.length > 0 && props.selected.length === props.rows.length,
)

const toggleAll = () => {
  emit('update:selected', allSelected.value ? [] : props.rows.map(keyOf))
}

const toggleRow = (row: T) => {
  const key = keyOf(row)
  emit(
    'update:selected',
    props.selected.includes(key)
      ? props.selected.filter((item) => item !== key)
      : [...props.selected, key],
  )
}

const hiddenClass = (column: Column) =>
  column.hideBelow === 'sm'
    ? 'hidden sm:table-cell'
    : column.hideBelow === 'md'
      ? 'hidden md:table-cell'
      : column.hideBelow === 'lg'
        ? 'hidden lg:table-cell'
        : ''
</script>

<template>
  <div class="overflow-hidden rounded-md border border-[var(--app-line)] bg-[var(--app-surface)]">
    <div class="overflow-x-auto">
      <table class="w-full border-collapse text-left">
        <caption class="sr-only">
          Tabela danych
        </caption>
        <thead>
          <tr class="border-b border-[var(--app-line)] bg-[var(--app-raised)]/40">
            <th v-if="selectable" class="w-8 px-2 py-1.5">
              <input
                type="checkbox"
                class="h-3 w-3 accent-[var(--color-accent)]"
                :checked="allSelected"
                aria-label="Zaznacz wszystkie wiersze"
                @change="toggleAll"
              />
            </th>
            <th
              v-for="column in columns"
              :key="column.key"
              scope="col"
              class="px-2.5 py-1.5 text-[10.5px] font-medium tracking-[0.08em] whitespace-nowrap text-[var(--app-muted)] uppercase"
              :class="[hiddenClass(column), column.align === 'right' ? 'text-right' : '']"
              :style="column.width ? { width: column.width } : undefined"
              :aria-sort="
                sortKey === column.key ? (sortDir === 'asc' ? 'ascending' : 'descending') : 'none'
              "
            >
              <button
                type="button"
                class="focus-ring inline-flex items-center gap-1 rounded-xs hover:text-[var(--app-dim)]"
                @click="toggleSort(column)"
              >
                {{ column.label }}
                <span v-if="sortKey === column.key" class="mono text-[9px]">
                  {{ sortDir === 'asc' ? '▲' : '▼' }}
                </span>
              </button>
            </th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="row in sorted"
            :key="keyOf(row)"
            class="group border-b border-[var(--app-line)] last:border-0 hover:bg-[var(--app-raised)]/50"
            :class="selected.includes(keyOf(row)) ? 'bg-[var(--app-raised)]/60' : ''"
            @click="emit('rowClick', row)"
          >
            <td v-if="selectable" class="px-2 py-1.5" @click.stop>
              <input
                type="checkbox"
                class="h-3 w-3 accent-[var(--color-accent)]"
                :checked="selected.includes(keyOf(row))"
                :aria-label="`Zaznacz wiersz ${keyOf(row)}`"
                @change="toggleRow(row)"
              />
            </td>
            <td
              v-for="column in columns"
              :key="column.key"
              class="px-2.5 text-[12.5px] text-[var(--app-dim)]"
              :class="[
                hiddenClass(column),
                column.align === 'right' ? 'text-right' : '',
                column.mono ? 'mono tabular-nums' : '',
                dense ? 'py-1.5' : 'py-2',
              ]"
            >
              <slot :name="`cell-${column.key}`" :row="row" :value="value(row, column)">
                {{ text(row, column) || '—' }}
              </slot>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
    <EmptyState
      v-if="!rows.length"
      :title="emptyTitle"
      :description="emptyDescription"
      class="border-t border-[var(--app-line)]"
    />
    <div
      v-if="$slots.footer"
      class="flex items-center justify-between gap-2 border-t border-[var(--app-line)] px-2.5 py-1.5"
    >
      <slot name="footer" />
    </div>
  </div>
</template>
