<!-- A wide layout for the 3D games: a slim header and the whole window for the play area. -->
<template>
  <div class="shell">
    <AppHeader compact />
    <main class="wide"><slot /></main>
  </div>
</template>
<style scoped>
.wide { flex: 1; width: 100%; padding: 0.5rem 1rem 0.75rem; }
</style>
