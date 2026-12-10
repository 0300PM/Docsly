<script setup lang="ts">
import AppButton from '@/components/ui/AppButton.vue'
</script>

<template>
  <div class="grid min-h-[calc(100dvh-3rem)] place-items-center p-6">
    <div class="flex flex-col items-center gap-3 text-center">
      <p class="mono text-[11px] tracking-[0.2em] text-[var(--app-muted)] uppercase">404</p>
      <h1 class="text-[22px] font-semibold tracking-tight">Nie ma tu nic</h1>
      <p class="max-w-sm text-[12.5px] text-[var(--app-muted)]">
        Adres nie istnieje w tej przestrzeni. Wróć do pulpitu albo otwórz szukanie skrótem Ctrl K.
      </p>
      <AppButton variant="primary" @click="$router.push('/')">Wróć do pulpitu</AppButton>
    </div>
  </div>
</template>
