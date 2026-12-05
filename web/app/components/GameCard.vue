<script setup lang="ts">
import type { GameInfo } from '~/utils/games'
import type { Online } from '~/composables/useHealth'
const props = defineProps<{ game: GameInfo; status?: Online }>()
const offline = computed(() => props.status === 'offline')
const card = ref<HTMLElement | null>(null)
const tilt = ref('')
const reduce = import.meta.client && window.matchMedia('(prefers-reduced-motion: reduce)').matches
function move(e: PointerEvent) {
  if (reduce || !card.value) return
  const r = card.value.getBoundingClientRect()
  const x = (e.clientX - r.left) / r.width - 0.5
  const y = (e.clientY - r.top) / r.height - 0.5
  tilt.value = `perspective(700px) rotateY(${(x * 8).toFixed(1)}deg) rotateX(${(-y * 8).toFixed(1)}deg) translateY(-4px)`
}
function leave() { tilt.value = '' }
</script>
<template>
  <article ref="card" class="cab" :class="[game.theme, { off: offline }]" :style="tilt ? { transform: tilt } : undefined" @pointermove="move" @pointerleave="leave">
    <header class="marquee pixel">{{ game.title }}</header>
    <div class="screen">
      <PixelArt :scene="game.slug" />
      <span v-if="status === 'online'" class="health on pixel">ONLINE</span>
      <span v-else-if="status === 'offline'" class="health off pixel">OFFLINE</span>
    </div>
    <div class="body">
      <div class="badges">
        <span class="badge pixel">{{ game.badge }}</span>
        <span class="tag">{{ game.framework }}</span>
      </div>
      <p class="tagline">{{ game.tagline }}</p>
      <p class="rule">{{ game.rule }}</p>
      <p v-if="offline" class="banner error" role="status">This game is offline right now. Try again soon.</p>
      <div class="actions">
        <NuxtLink v-if="!offline" class="btn pixel" :to="`/games/${game.slug}`">PLAY</NuxtLink>
        <span v-else class="btn pixel" aria-disabled="true" style="opacity: .5; cursor: not-allowed">PLAY</span>
        <NuxtLink class="btn ghost" :to="`/games/${game.slug}/leaderboard`">Leaderboard</NuxtLink>
      </div>
    </div>
  </article>
</template>
<style scoped>
.cab { display: flex; flex-direction: column; background: var(--surface); border: 4px solid var(--accent); border-radius: 6px;
  box-shadow: 0 0 0 3px #000, 0 0 22px color-mix(in srgb, var(--accent) 45%, transparent), 6px 6px 0 #000; transition: transform 0.15s ease, box-shadow 0.2s; animation: float 4s ease-in-out infinite; }
.cab:hover { box-shadow: 0 0 0 3px #000, 0 0 36px color-mix(in srgb, var(--accent) 80%, transparent), 6px 6px 0 #000; animation: none; }
.cab.off { filter: grayscale(0.6); }
.marquee { text-align: center; font-size: 0.7rem; padding: 0.8rem 0.5rem; background: var(--accent); color: var(--accent-ink); text-shadow: 1px 1px 0 rgba(255, 255, 255, 0.35); }
.screen { position: relative; margin: 0.8rem; border: 4px solid #000; background: #000; box-shadow: inset 0 0 0 2px var(--line); }
.screen::after { content: ''; position: absolute; inset: 0; background: repeating-linear-gradient(0deg, rgba(0, 0, 0, 0.22) 0 1px, transparent 1px 3px); pointer-events: none; }
.health { position: absolute; top: 6px; right: 6px; font-size: 0.45rem; padding: 0.25rem 0.4rem; z-index: 1; }
.health.on { background: var(--ok); color: var(--accent-ink); }
.health.off { background: var(--danger); color: #1b0008; }
.body { padding: 0 1rem 1rem; display: flex; flex-direction: column; gap: 0.5rem; flex: 1; }
.badges { display: flex; gap: 0.5rem; flex-wrap: wrap; align-items: center; }
.badge { font-size: 0.5rem; background: var(--accent-2); color: var(--accent-ink); padding: 0.3rem 0.5rem; }
.tag { font-size: 0.72rem; font-weight: 700; letter-spacing: 0.05em; text-transform: uppercase; color: var(--accent); border: 2px solid var(--accent); padding: 0.1rem 0.5rem; }
.tagline { color: var(--accent-2); font-weight: 700; margin: 0; }
.rule { color: var(--muted); flex: 1; margin: 0 0 0.5rem; }
.actions { display: flex; gap: 0.6rem; flex-wrap: wrap; }
</style>
