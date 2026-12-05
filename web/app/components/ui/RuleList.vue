<script setup lang="ts">
defineProps<{ title: string; items: { id: string; label: string; ok: boolean }[] }>()
</script>
<template>
  <ul class="rules" aria-live="polite">
    <li class="rules-title">{{ title }}</li>
    <li v-for="r in items" :key="r.id" class="item" :class="{ ok: r.ok }">{{ r.label }}</li>
  </ul>
</template>
