<script setup lang="ts">
// Hand-drawn pixel scenes as rectangles. Decoration only.
defineProps<{ scene: 'mystery' | 'kitchen' | 'quiz' }>()
</script>
<template>
  <svg viewBox="0 0 64 32" shape-rendering="crispEdges" role="img" :aria-label="`${scene} pixel art`" class="art">
    <template v-if="scene === 'mystery'">
      <rect width="64" height="32" fill="#1b1040" />
      <rect x="46" y="3" width="8" height="8" fill="#fff6b0" /><rect x="49" y="3" width="5" height="8" fill="#1b1040" />
      <rect x="6" y="5" width="1" height="1" fill="#fff" /><rect x="20" y="8" width="1" height="1" fill="#fff" /><rect x="34" y="4" width="1" height="1" fill="#fff" />
      <rect x="12" y="14" width="40" height="18" fill="#3a2352" /><rect x="8" y="20" width="8" height="12" fill="#2d1c43" /><rect x="48" y="20" width="8" height="12" fill="#2d1c43" />
      <rect x="26" y="8" width="12" height="6" fill="#4a2e6b" /><rect x="30" y="4" width="4" height="4" fill="#4a2e6b" />
      <rect x="28" y="22" width="8" height="10" fill="#0d0a0d" /><rect x="29" y="23" width="6" height="9" fill="#ffb347" />
      <rect x="16" y="18" width="4" height="4" fill="#ffe14d" /><rect x="44" y="18" width="4" height="4" fill="#ffe14d" /><rect x="22" y="18" width="3" height="4" fill="#37e8ff" />
    </template>
    <template v-else-if="scene === 'kitchen'">
      <rect width="64" height="32" fill="#2a1408" />
      <rect x="8" y="3" width="18" height="29" fill="#e8f0ff" /><rect x="8" y="3" width="18" height="2" fill="#fff" /><rect x="8" y="14" width="18" height="2" fill="#8fa0c8" />
      <rect x="22" y="7" width="2" height="5" fill="#8fa0c8" /><rect x="22" y="19" width="2" height="6" fill="#8fa0c8" />
      <rect x="11" y="18" width="4" height="4" fill="#ff4f6d" /><rect x="16" y="20" width="4" height="2" fill="#4dffb0" />
      <rect x="34" y="20" width="22" height="3" fill="#555b70" /><rect x="54" y="19" width="8" height="2" fill="#555b70" /><rect x="36" y="17" width="18" height="3" fill="#ff8a3d" />
      <rect x="42" y="10" width="2" height="4" fill="#fff" /><rect x="46" y="8" width="2" height="5" fill="#fff" /><rect x="38" y="9" width="2" height="4" fill="#fff" />
      <rect x="38" y="2" width="16" height="4" fill="#fff" /><rect x="40" y="0" width="12" height="3" fill="#fff" />
    </template>
    <template v-else>
      <rect width="64" height="32" fill="#0a0b2a" />
      <rect x="24" y="6" width="16" height="16" fill="#ffe14d" /><rect x="24" y="22" width="16" height="2" fill="#b58f00" /><rect x="26" y="8" width="12" height="12" fill="#ffd11a" />
      <rect x="28" y="9" width="8" height="3" fill="#12082e" /><rect x="33" y="12" width="3" height="3" fill="#12082e" /><rect x="30" y="15" width="3" height="2" fill="#12082e" /><rect x="30" y="18" width="3" height="2" fill="#12082e" />
      <rect x="8" y="4" width="2" height="8" fill="#37e8ff" /><rect x="6" y="8" width="6" height="2" fill="#37e8ff" /><rect x="50" y="18" width="2" height="8" fill="#ff4fd8" /><rect x="48" y="22" width="6" height="2" fill="#ff4fd8" />
      <rect x="12" y="22" width="6" height="2" fill="#4dffb0" /><rect x="44" y="6" width="6" height="2" fill="#b49bff" />
      <rect x="0" y="28" width="64" height="4" fill="#1a1d40" />
    </template>
  </svg>
</template>
<style scoped>
.art { width: 100%; display: block; image-rendering: pixelated; }
</style>
