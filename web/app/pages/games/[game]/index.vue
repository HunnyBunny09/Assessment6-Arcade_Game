<script setup lang="ts">
// Placeholder until the real game screen exists. Real pages in pages/games/<name>/ take priority over this one.
const route = useRoute()
const game = gameInfo(route.params.game)
if (!game) throw createError({ statusCode: 404, statusMessage: 'Game not found', fatal: true })
useHead({ title: `${game.title} · PlayHaven Arcade` })
</script>
<template>
  <section v-if="game" :class="game.theme">
    <NuxtLink to="/" class="back">← Back to Games</NuxtLink>
    <h1>{{ game.title }}</h1>
    <p>{{ game.tagline }}</p>
    <StatusBanner kind="info" text="This game screen is not built yet." />
  </section>
</template>
<style scoped>.back { display: inline-block; margin-bottom: 1rem; }</style>
