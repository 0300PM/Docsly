<script setup lang="ts">
import { computed, useId } from 'vue'

const props = withDefaults(
  defineProps<{
    modelValue: string
    label?: string
    placeholder?: string
    type?: 'text' | 'email' | 'password' | 'date' | 'number' | 'url' | 'search'
    hint?: string
    error?: string
    required?: boolean
    rows?: number
    disabled?: boolean
    readonly?: boolean
    step?: string
    min?: string
    maxlength?: number
    autocomplete?: string
    inputmode?: 'text' | 'numeric' | 'decimal' | 'email' | 'url' | 'search'
  }>(),
  {
    label: '',
    placeholder: '',
    type: 'text',
    hint: '',
    error: '',
    required: false,
    rows: 3,
    disabled: false,
    readonly: false,
    step: undefined,
    min: undefined,
    maxlength: undefined,
    inputmode: undefined,
    autocomplete: 'off',
  },
)
const emit = defineEmits<{ 'update:modelValue': [value: string] }>()

const fieldId = useId()
const hintId = `${fieldId}-hint`
const errorId = `${fieldId}-error`
const describedBy = computed(() => (props.error ? errorId : props.hint ? hintId : undefined))
const isTextarea = computed(() => props.type === 'text' && props.rows > 1)

const onInput = (event: Event) => {
  const target = event.target as HTMLInputElement | HTMLTextAreaElement
  emit('update:modelValue', target.value)
}
</script>

<template>
  <div class="flex flex-col">
    <label v-if="label" class="label" :for="fieldId">
      {{ label }}
      <span v-if="required" class="text-[var(--color-accent)]" aria-hidden="true">*</span>
    </label>
    <textarea
      v-if="isTextarea"
      :id="fieldId"
      class="field resize-y leading-relaxed"
      :value="modelValue"
      :placeholder="placeholder"
      :rows="rows"
      :disabled="disabled"
      :readonly="readonly"
      :required="required"
      :maxlength="maxlength"
      :aria-describedby="describedBy"
      :aria-invalid="Boolean(error) || undefined"
      @input="onInput"
    />
    <input
      v-else
      :id="fieldId"
      class="field"
      :type="type"
      :value="modelValue"
      :placeholder="placeholder"
      :disabled="disabled"
      :readonly="readonly"
      :required="required"
      :step="step"
      :min="min"
      :maxlength="maxlength"
      :inputmode="inputmode"
      :autocomplete="autocomplete"
      :aria-describedby="describedBy"
      :aria-invalid="Boolean(error) || undefined"
      @input="onInput"
    />
    <p
      v-if="error"
      :id="errorId"
      class="mt-1 text-[11.5px] text-[var(--color-danger)]"
      role="alert"
    >
      {{ error }}
    </p>
    <p v-else-if="hint" :id="hintId" class="mt-1 text-[11.5px] text-[var(--app-muted)]">
      {{ hint }}
    </p>
  </div>
</template>
