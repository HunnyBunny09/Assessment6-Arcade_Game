<script setup lang="ts">
defineProps<{ kind: 'error' | 'success' | 'info'; text: string }>()
</script>
<template>
  <p class="banner" :class="kind" :role="kind === 'error' ? 'alert' : 'status'">{{ text }}</p>
</template>
