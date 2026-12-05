<script setup lang="ts">
import { GAME_LIST } from '~/utils/games'
const { player } = useSession()
const { status } = useHealth()
useHead({ title: 'Games · PlayHaven Arcade' })
</script>
<template>
  <section>
    <div class="hello">
      <span class="ready pixel"><i aria-hidden="true" /> READY PLAYER 1</span>
      <h1 class="pixel">WELCOME, {{ player?.username }}</h1>
      <p class="intro">Game ID <code>{{ player?.game_id }}</code>. Pick a cabinet. Each game runs on a different AI framework.</p>
    </div>
    <div class="grid">
      <GameCard v-for="game in GAME_LIST" :key="game.slug" :game="game" :status="status[game.slug]" />
    </div>
  </section>
</template>
<style scoped>
.hello { margin-bottom: 1.5rem; }
h1 { font-size: 1.1rem; text-shadow: 3px 3px 0 #000; margin: 0.8rem 0 0.5rem; }
.ready { display: inline-flex; align-items: center; gap: 0.5rem; font-size: 0.55rem; color: var(--accent-ink); background: var(--ok); padding: 0.4rem 0.7rem; box-shadow: 3px 3px 0 #000; }
.ready i { width: 8px; height: 8px; background: var(--accent-ink); animation: blink 1s steps(2) infinite; }
.intro { color: var(--muted); margin: 0; }
code { font-family: var(--mono); color: var(--accent-2); }
.grid { display: grid; gap: 1.5rem; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); }
@media (min-width: 960px) { .grid { grid-template-columns: repeat(3, 1fr); } }
</style>
