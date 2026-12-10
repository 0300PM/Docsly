<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(
  defineProps<{
    modelValue: string
    label?: string
    placeholder?: string
    type?: 'text' | 'email' | 'password' | 'date' | 'number' | 'url'
    hint?: string
    error?: string
    required?: boolean
    rows?: number
    disabled?: boolean
    step?: string
    min?: string
  }>(),
  { label: '', placeholder: '', type: 'text', hint: '', error: '', required: false, rows: 3, disabled: false },
)
const emit = defineEmits<{ 'update:modelValue': [value: string] }>()

const id = `field-${Math.random().toString(36).slice(2, 9)}`
const describedBy = computed(() => (props.error ? `${id}-error` : props.hint ? `${id}-hint` : undefined))
</script>

<template>
  <div class="flex flex-col">
    <label v-if="label" class="label" :for="id">
      {{ label }}
      <span v-if="required" class="text-[var(--color-accent)]">*</span>
    </label>
    <textarea
      v-if="type === 'text' && rows > 1"
      :id="id"
      class="field resize-y leading-relaxed"
      :value="modelValue"
      :placeholder="placeholder"
      :rows="rows"
      :disabled="disabled"
      :required="required"
      :aria-describedby="describedBy"
      :aria-invalid="Boolean(error)"
      @input="emit('update:modelValue', ($event.target as HTMLTextAreaElement).value)"
    />
    <input
      v-else
      :id="id"
      class="field"
      :type="type"
      :value="modelValue"
      :placeholder="placeholder"
      :disabled="disabled"
      :required="required"
      :step="step"
      :min="min"
      :aria-describedby="describedBy"
      :aria-invalid="Boolean(error)"
      @input="emit('update:modelValue', ($event.target as HTMLInputElement).value)"
    />
    <p v-if="error" :id="`${id}-error`" class="mt-1 text-[11px] text-[var(--color-danger)]">{{ error }}</p>
    <p v-else-if="hint" :id="`${id}-hint`" class="mt-1 text-[11px] text-[var(--app-muted)]">{{ hint }}</p>
  </div>
</template>
