<script setup lang="ts">
const route = useRoute()
const game = gameInfo(route.params.game)
if (!game) throw createError({ statusCode: 404, statusMessage: 'Game not found', fatal: true })
useHead({ title: `${game.title} leaderboard · PlayHaven Arcade`, bodyAttrs: { class: game.theme } })
const { board, loading, error, load } = useLeaderboard(game.slug)
onMounted(load)
</script>
<template>
  <section v-if="game">
    <NuxtLink to="/" class="back">← Back to Games</NuxtLink>
    <h1 class="pixel">{{ game.title.toUpperCase() }}</h1>
    <p class="sub pixel">HIGH SCORES</p>
    <StatusBanner v-if="error" kind="error" :text="error" />
    <p v-if="loading && !board" role="status">Loading scores…</p>
    <LeaderboardTable v-if="board" :game="game.slug" :board="board" />
    <div class="actions">
      <button class="btn ghost" :disabled="loading" @click="load">{{ loading ? 'Refreshing…' : 'Refresh' }}</button>
      <NuxtLink class="btn pixel" :to="`/games/${game.slug}`">PLAY</NuxtLink>
    </div>
    <p class="note">Scores are recorded by the server when a game ends. Boards may be up to 30 seconds behind.</p>
  </section>
</template>
<style scoped>
.back { display: inline-block; margin-bottom: 1rem; }
h1 { font-size: 1.1rem; text-shadow: 3px 3px 0 #000; margin: 0; }
.sub { color: var(--accent); font-size: 0.7rem; margin: 0.5rem 0 1.25rem; }
.actions { display: flex; gap: 0.75rem; margin: 1.25rem 0 0.75rem; }
.note { color: var(--muted); font-size: 0.88rem; }
</style>
