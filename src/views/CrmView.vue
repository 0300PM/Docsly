<script setup lang="ts">
import { computed, ref } from 'vue'
import AppButton from '@/components/ui/AppButton.vue'
import AppField from '@/components/ui/AppField.vue'
import AppModal from '@/components/ui/AppModal.vue'
import Badge from '@/components/ui/Badge.vue'
import EmptyState from '@/components/ui/EmptyState.vue'
import SearchField from '@/components/ui/SearchField.vue'
import SegmentedTabs from '@/components/ui/SegmentedTabs.vue'
import FilterBar from '@/components/ui/FilterBar.vue'
import MetricCard from '@/components/ui/MetricCard.vue'
import PageHeader from '@/components/ui/PageHeader.vue'
import { Building2, Plus, Trash } from '@/components/ui/icon-registry'
import { CONTACT_STATUS_LABEL } from '@/domain/labels'
import { formatDate, initials, matches, money } from '@/domain/metrics'
import type { Contact, Organization, RecordStatus } from '@/domain/models'
import { useSettingsStore } from '@/stores/settings'
import { useWorkspaceStore } from '@/stores/workspace'

const workspace = useWorkspaceStore()
const settings = useSettingsStore()

const tab = ref('contacts')
const query = ref('')
const contactModal = ref(false)
const organizationModal = ref(false)
const selectedContactId = ref<string | null>(null)

const contactForm = ref({
  name: '',
  email: '',
  phone: '',
  organization: '',
  role: '',
  status: 'warm' as RecordStatus,
  value: '',
  source: '',
  notes: '',
})
const organizationForm = ref({ name: '', category: '', size: '', website: '' })

const tabs = computed(() => [
  { id: 'contacts', label: 'Kontakty', count: workspace.data.contacts.length },
  { id: 'organizations', label: 'Organizacje', count: workspace.data.organizations.length },
])

const contacts = computed(() =>
  workspace.data.contacts
    .filter((contact) =>
      matches(query.value, contact.name, contact.email, contact.organization, contact.role),
    )
    .sort((a, b) => b.value - a.value),
)

const organizations = computed(() =>
  workspace.data.organizations.filter((organization) =>
    matches(query.value, organization.name, organization.category, organization.website),
  ),
)

const selectedContact = computed<Contact | null>(
  () =>
    workspace.data.contacts.find((contact) => contact.id === selectedContactId.value) ??
    contacts.value[0] ??
    null,
)

const statusTone = (status: RecordStatus) =>
  status === 'hot' ? 'accent' : status === 'warm' ? 'neutral' : 'neutral'

const createContact = () => {
  const name = contactForm.value.name.trim()
  if (!name) return
  const contact = workspace.add('contacts', {
    name,
    email: contactForm.value.email.trim(),
    phone: contactForm.value.phone.trim(),
    organization: contactForm.value.organization.trim(),
    role: contactForm.value.role.trim(),
    status: contactForm.value.status,
    value: Number(contactForm.value.value) || 0,
    source: contactForm.value.source.trim(),
    lastContact: new Date().toISOString(),
    notes: contactForm.value.notes.trim(),
  } as unknown as Omit<Contact, 'id' | 'createdAt' | 'updatedAt'>)
  workspace.log('note', 'Dodano kontakt', name)
  selectedContactId.value = contact.id
  contactModal.value = false
  contactForm.value = {
    name: '',
    email: '',
    phone: '',
    organization: '',
    role: '',
    status: 'warm',
    value: '',
    source: '',
    notes: '',
  }
}

const createOrganization = () => {
  const name = organizationForm.value.name.trim()
  if (!name) return
  workspace.add('organizations', {
    name,
    category: organizationForm.value.category.trim(),
    size: organizationForm.value.size.trim(),
    website: organizationForm.value.website.trim(),
  } as unknown as Omit<Organization, 'id' | 'createdAt' | 'updatedAt'>)
  organizationModal.value = false
  organizationForm.value = { name: '', category: '', size: '', website: '' }
}
</script>

<template>
  <div class="flex w-full flex-col gap-3 p-3 sm:p-4">
    <PageHeader
      title="Kontakty"
      breadcrumb="Dane"
      description="Relacje handlowe: osoby, organizacje i wartość przypisanych szans."
    >
      <template #actions>
        <AppButton
          variant="primary"
          size="sm"
          :icon="Plus"
          @click="tab === 'contacts' ? (contactModal = true) : (organizationModal = true)"
        >
          {{ tab === 'contacts' ? 'Nowy kontakt' : 'Nowa organizacja' }}
        </AppButton>
      </template>
    </PageHeader>

    <section class="grid grid-cols-2 gap-2.5 lg:grid-cols-4" aria-label="Wskaźniki relacji">
      <MetricCard
        label="Kontakty"
        :value="workspace.data.contacts.length"
        hint="wszystkie osoby"
        tone="accent"
      />
      <MetricCard
        label="Organizacje"
        :value="workspace.data.organizations.length"
        hint="firmy w bazie"
      />
      <MetricCard
        label="Gorące"
        :value="workspace.data.contacts.filter((contact) => contact.status === 'hot').length"
        hint="status gorący"
      />
      <MetricCard
        label="Wartość"
        :value="
          money(
            workspace.data.contacts.reduce((sum, contact) => sum + contact.value, 0),
            settings.settings.currency,
            settings.settings.locale,
          )
        "
        hint="suma przypisanych szans"
      />
    </section>

    <FilterBar label="Filtry kontaktów">
      <SearchField v-model="query" placeholder="Szukaj kontaktów…" class="w-full max-w-xs" />
      <SegmentedTabs v-model="tab" :tabs="tabs" class="min-w-0 flex-1" label="Widoki kontaktów" />
    </FilterBar>

    <div v-if="tab === 'contacts'" class="grid gap-3 lg:grid-cols-[1fr_300px]">
      <div
        class="overflow-hidden rounded-md border border-[var(--app-line)] bg-[var(--app-surface)]"
      >
        <table v-if="contacts.length" class="w-full text-left text-[12.5px]">
          <caption class="sr-only">
            Kontakty w przestrzeni
          </caption>
          <thead
            class="border-b border-[var(--app-line)] text-[11px] tracking-[0.06em] text-[var(--app-muted)] uppercase"
          >
            <tr>
              <th scope="col" class="px-3 py-2 font-medium">Osoba</th>
              <th scope="col" class="hidden px-3 py-2 font-medium sm:table-cell">Organizacja</th>
              <th scope="col" class="px-3 py-2 font-medium">Status</th>
              <th scope="col" class="hidden px-3 py-2 text-right font-medium md:table-cell">
                Wartość
              </th>
              <th scope="col" class="px-3 py-2"><span class="sr-only">Akcje</span></th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="contact in contacts"
              :key="contact.id"
              class="group cursor-pointer border-b border-[var(--app-line)] last:border-0 hover:bg-[var(--app-raised)]"
              :class="selectedContact?.id === contact.id ? 'bg-[var(--app-raised)]' : ''"
              :aria-selected="selectedContact?.id === contact.id"
              tabindex="0"
              @click="selectedContactId = contact.id"
              @keydown.enter.prevent="selectedContactId = contact.id"
              @keydown.space.prevent="selectedContactId = contact.id"
            >
              <td class="px-3 py-2">
                <div class="flex items-center gap-2">
                  <span
                    class="mono grid h-6 w-6 shrink-0 place-items-center rounded-sm border border-[var(--app-line-strong)] text-[11px] text-[var(--app-dim)]"
                    aria-hidden="true"
                  >
                    {{ initials(contact.name) }}
                  </span>
                  <div class="min-w-0">
                    <p class="truncate">{{ contact.name }}</p>
                    <p class="truncate text-[11px] text-[var(--app-muted)]">
                      {{ contact.email || contact.role }}
                    </p>
                  </div>
                </div>
              </td>
              <td class="hidden px-3 py-2 text-[var(--app-dim)] sm:table-cell">
                {{ contact.organization || '—' }}
              </td>
              <td class="px-3 py-2">
                <Badge
                  :label="CONTACT_STATUS_LABEL[contact.status]"
                  :tone="statusTone(contact.status)"
                />
              </td>
              <td class="mono hidden px-3 py-2 text-right md:table-cell">
                {{ money(contact.value, settings.settings.currency, settings.settings.locale) }}
              </td>
              <td class="px-3 py-2 text-right">
                <button
                  type="button"
                  class="focus-ring grid h-8 w-8 place-items-center rounded-sm text-[var(--app-muted)] hover:text-[var(--color-danger)]"
                  :aria-label="`Usuń kontakt ${contact.name}`"
                  @click.stop="workspace.remove('contacts', contact.id)"
                >
                  <Trash :size="12" aria-hidden="true" />
                </button>
              </td>
            </tr>
          </tbody>
        </table>
        <EmptyState
          v-else
          title="Brak kontaktów"
          description="Dodaj osoby, z którymi pracujesz, i powiąż je z pipeline."
          :icon="Building2"
          action-label="Dodaj kontakt"
          @action="contactModal = true"
        />
      </div>

      <aside
        v-if="selectedContact"
        class="flex flex-col gap-3 rounded-md border border-[var(--app-line)] bg-[var(--app-surface)] p-3"
      >
        <div>
          <p class="text-[13px] font-semibold">{{ selectedContact.name }}</p>
          <p class="text-[11.5px] text-[var(--app-muted)]">
            {{ selectedContact.role || 'Brak stanowiska' }}
          </p>
        </div>
        <dl class="flex flex-col gap-1.5 text-[11.5px]">
          <div class="flex justify-between gap-2">
            <dt class="text-[var(--app-muted)]">E-mail</dt>
            <dd class="truncate">{{ selectedContact.email || '—' }}</dd>
          </div>
          <div class="flex justify-between gap-2">
            <dt class="text-[var(--app-muted)]">Telefon</dt>
            <dd class="mono">{{ selectedContact.phone || '—' }}</dd>
          </div>
          <div class="flex justify-between gap-2">
            <dt class="text-[var(--app-muted)]">Organizacja</dt>
            <dd class="truncate">{{ selectedContact.organization || '—' }}</dd>
          </div>
          <div class="flex justify-between gap-2">
            <dt class="text-[var(--app-muted)]">Źródło</dt>
            <dd>{{ selectedContact.source || '—' }}</dd>
          </div>
          <div class="flex justify-between gap-2">
            <dt class="text-[var(--app-muted)]">Kontakt</dt>
            <dd>{{ formatDate(selectedContact.lastContact, settings.settings.locale) }}</dd>
          </div>
        </dl>
        <p
          v-if="selectedContact.notes"
          class="rounded-sm border border-[var(--app-line)] p-2 text-[11.5px] text-[var(--app-dim)]"
        >
          {{ selectedContact.notes }}
        </p>
      </aside>
    </div>

    <div v-else class="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
      <article
        v-for="organization in organizations"
        :key="organization.id"
        class="group flex flex-col gap-1 rounded-md border border-[var(--app-line)] bg-[var(--app-surface)] p-3"
      >
        <div class="flex items-start justify-between gap-2">
          <p class="text-[12.5px] font-medium">{{ organization.name }}</p>
          <button
            type="button"
            class="focus-ring grid h-8 w-8 place-items-center rounded-sm text-[var(--app-muted)] hover:text-[var(--color-danger)]"
            :aria-label="`Usuń organizację ${organization.name}`"
            @click="workspace.remove('organizations', organization.id)"
          >
            <Trash :size="11" aria-hidden="true" />
          </button>
        </div>
        <p class="text-[11.5px] text-[var(--app-muted)]">
          {{ organization.category || 'Brak kategorii' }} · {{ organization.size || '—' }}
        </p>
        <p class="mono truncate text-[11px] text-[var(--app-dim)]">
          {{ organization.website || '—' }}
        </p>
      </article>
      <div
        v-if="!organizations.length"
        class="sm:col-span-2 lg:col-span-3 rounded-md border border-[var(--app-line)] bg-[var(--app-surface)]"
      >
        <EmptyState
          title="Brak organizacji"
          description="Grupuj kontakty według firm i zespołów."
          :icon="Building2"
          action-label="Dodaj organizację"
          @action="organizationModal = true"
        />
      </div>
    </div>

    <AppModal :open="contactModal" title="Nowy kontakt" @close="contactModal = false">
      <form class="flex flex-col gap-3" @submit.prevent="createContact">
        <AppField v-model="contactForm.name" label="Imię i nazwisko" required />
        <div class="grid grid-cols-2 gap-3">
          <AppField v-model="contactForm.email" label="E-mail" type="email" />
          <AppField v-model="contactForm.phone" label="Telefon" />
        </div>
        <div class="grid grid-cols-2 gap-3">
          <AppField v-model="contactForm.organization" label="Organizacja" />
          <AppField v-model="contactForm.role" label="Stanowisko" />
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="label" for="contact-status">Status</label>
            <select id="contact-status" v-model="contactForm.status" class="field">
              <option v-for="(label, key) in CONTACT_STATUS_LABEL" :key="key" :value="key">
                {{ label }}
              </option>
            </select>
          </div>
          <AppField v-model="contactForm.value" label="Wartość" type="number" min="0" />
        </div>
        <AppField v-model="contactForm.notes" label="Notatki" :rows="3" />
        <div class="flex justify-end gap-2 pt-1">
          <AppButton @click="contactModal = false">Anuluj</AppButton>
          <AppButton variant="primary" type="submit">Dodaj</AppButton>
        </div>
      </form>
    </AppModal>

    <AppModal :open="organizationModal" title="Nowa organizacja" @close="organizationModal = false">
      <form class="flex flex-col gap-3" @submit.prevent="createOrganization">
        <AppField v-model="organizationForm.name" label="Nazwa" required />
        <div class="grid grid-cols-2 gap-3">
          <AppField v-model="organizationForm.category" label="Kategoria" placeholder="Software" />
          <AppField v-model="organizationForm.size" label="Wielkość" placeholder="11–50" />
        </div>
        <AppField
          v-model="organizationForm.website"
          label="Strona"
          type="url"
          placeholder="https://"
        />
        <div class="flex justify-end gap-2 pt-1">
          <AppButton @click="organizationModal = false">Anuluj</AppButton>
          <AppButton variant="primary" type="submit">Dodaj</AppButton>
        </div>
      </form>
    </AppModal>
  </div>
</template>
