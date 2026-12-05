<script setup lang="ts">
import type { PasswordRule } from '~/utils/passwords'
defineProps<{ rules: PasswordRule[]; title?: string }>()
</script>
<template>
  <ul class="rules" aria-live="polite">
    <li class="rules-title">{{ title ?? 'PASSWORD RULES' }}</li>
    <li v-for="r in rules" :key="r.id" class="item" :class="{ ok: r.ok }">{{ r.label }}</li>
    <li>Not a very common password (checked when you submit)</li>
  </ul>
</template>
