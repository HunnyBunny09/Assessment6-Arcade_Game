<script setup lang="ts">
defineProps<{ compact?: boolean }>()
const { player, logout } = useSession()
const leaving = ref(false)
async function out(everywhere = false) { leaving.value = true; await logout(everywhere); leaving.value = false }
</script>
<template>
  <header class="topbar" :class="{ compact }">
    <NuxtLink to="/" class="logo"><i class="coin" aria-hidden="true" />PLAYHAVEN <span>ARCADE</span></NuxtLink>
    <nav class="nav" aria-label="Main">
      <NuxtLink to="/" exact-active-class="router-link-active">Games</NuxtLink>
    </nav>
    <div class="spacer" />
    <span v-if="player" class="who">
      <span class="p1">P1</span> <strong>{{ player.username }}</strong>
      <span class="gid" title="Your Game ID">{{ player.game_id }}</span>
    </span>
    <details v-if="player" class="acct">
      <summary class="btn ghost" aria-label="Account menu">Account</summary>
      <div class="menu">
        <button class="btn link" :disabled="leaving" @click="out(true)">Sign out everywhere</button>
        <small>Ends your session on every device.</small>
      </div>
    </details>
    <button class="btn ghost" :disabled="leaving" @click="out(false)">{{ leaving ? 'Signing out…' : 'Sign out' }}</button>
  </header>
</template>
<style scoped>
.p1 { font-family: var(--pixel); font-size: 0.55rem; background: var(--accent-3); color: var(--accent-ink); padding: 0.2rem 0.35rem; margin-right: 0.3rem; }
.gid { font-family: var(--mono); font-size: 0.8rem; color: var(--accent-2); border: 1px solid var(--line); padding: 0.05rem 0.4rem; margin-left: 0.4rem; }
.acct { position: relative; }
.acct summary { list-style: none; }
.acct summary::-webkit-details-marker { display: none; }
.menu { position: absolute; right: 0; top: calc(100% + 0.5rem); min-width: 230px; background: var(--surface); border: 3px solid var(--line); padding: 0.75rem; display: grid; gap: 0.3rem; z-index: 20; box-shadow: 4px 4px 0 #000; }
.menu small { color: var(--muted); }
.compact { padding: 0.35rem 1rem; gap: 0.75rem; }
.compact .logo { font-size: 0.7rem; }
.compact .btn { padding: 0.3rem 0.8rem; font-size: 0.85rem; }
.compact .nav a { padding: 0.25rem 0.6rem; }
@media (max-width: 720px) { .who .gid { display: none; } }
</style>
