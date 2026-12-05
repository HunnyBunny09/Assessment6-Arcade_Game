<script setup lang="ts">
// The painted Quiz Showdown studio (plain SVG on a 1600 x 576 canvas, no outside images). Two layers sandwich the
// characters: the back wall and floor behind them, and the contestant desks in front of their legs.
// `theme` changes the look of the round only. It never affects play.
import type { RoundTheme } from '~/utils/studiomap'
import { CHAR_X, charW } from '~/utils/studiomap'

const props = defineProps<{ theme: RoundTheme; layer: 'back' | 'front' }>()
const uid = useId()
const W = 1600
const H = 576
const px = (pct: number, of = W) => (pct / 100) * of
const desks = (['rookie', 'professor', 'joker'] as const).map((id) => ({ id, x: px(CHAR_X[id] - charW(id) * 0.62), w: px(charW(id) * 1.24), y: px(86, H) }))
const seats = Array.from({ length: 34 }, (_, i) => ({ x: 24 + i * 47 + (i % 2) * 14, row: i % 2, c: ['#1b1238', '#241a4a', '#2c2158', '#181030'][i % 4] }))
const motifs = computed(() => props.theme.motif)
</script>
<template>
  <svg v-if="layer === 'back'" class="bd" viewBox="0 0 1600 576" preserveAspectRatio="none" aria-hidden="true">
    <defs>
      <linearGradient :id="`w${uid}`" x1="0" y1="0" x2="0" y2="1"><stop offset="0" :stop-color="theme.sky" /><stop offset="1" :stop-color="theme.wall" /></linearGradient>
      <linearGradient :id="`f${uid}`" x1="0" y1="0" x2="0" y2="1"><stop offset="0" :stop-color="theme.floor" /><stop offset="1" stop-color="#05030c" /></linearGradient>
      <linearGradient :id="`b${uid}`" x1="0" y1="0" x2="0" y2="1"><stop offset="0" :stop-color="theme.beam" stop-opacity="0.55" /><stop offset="1" :stop-color="theme.beam" stop-opacity="0" /></linearGradient>
      <radialGradient :id="`g${uid}`" cx="50%" cy="0%" r="70%"><stop offset="0" :stop-color="theme.accent" stop-opacity="0.45" /><stop offset="1" :stop-color="theme.accent" stop-opacity="0" /></radialGradient>
      <pattern :id="`p${uid}`" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0 H0 V40" fill="none" :stroke="theme.accent" stroke-opacity="0.14" stroke-width="1.5" /></pattern>
    </defs>
    <rect width="1600" height="576" :fill="`url(#w${uid})`" />
    <rect width="1600" height="576" :fill="`url(#g${uid})`" />

    <!-- motifs: each round has its own look -->
    <g v-if="motifs === 'mystery'" :fill="theme.accent" opacity="0.2" font-family="system-ui,sans-serif" font-weight="900">
      <text x="300" y="120" font-size="90">?</text><text x="1010" y="100" font-size="60">?</text><text x="1500" y="200" font-size="110">?</text><text x="30" y="260" font-size="70">?</text>
      <ellipse cx="400" cy="300" rx="420" ry="26" opacity="0.5" /><ellipse cx="1200" cy="330" rx="480" ry="30" opacity="0.4" />
    </g>
    <g v-else-if="motifs === 'logic'"><rect width="1600" height="576" :fill="`url(#p${uid})`" /><g :stroke="theme.accent" stroke-opacity="0.3" stroke-width="3" fill="none"><path d="M0 120 H260 V60 H420 M1180 40 H1340 V140 H1600 M0 300 H120 V230" /></g><g :fill="theme.accent" opacity="0.5"><circle cx="260" cy="120" r="7" /><circle cx="420" cy="60" r="7" /><circle cx="1340" cy="140" r="7" /><circle cx="120" cy="300" r="7" /></g></g>
    <g v-else-if="motifs === 'observation'" fill="none" :stroke="theme.accent" stroke-opacity="0.22" stroke-width="3"><circle cx="1180" cy="190" r="150" /><circle cx="1180" cy="190" r="104" /><circle cx="1180" cy="190" r="56" /><circle cx="170" cy="300" r="110" /><circle cx="170" cy="300" r="64" /><path d="M0 190 H1600 M1180 0 V576" stroke-opacity="0.08" /></g>
    <g v-else-if="motifs === 'pressure'"><path v-for="n in 14" :key="n" :d="`M${n * 124 - 90} 0 l70 0 l-170 280 l-70 0Z`" :fill="theme.accent" opacity="0.07" /><rect y="0" width="1600" height="10" :fill="theme.accent" opacity="0.6" /></g>
    <g v-else :fill="theme.accent" opacity="0.5"><path v-for="n in 12" :key="n" :d="`M${n * 130 + 20} ${40 + (n % 4) * 36} l4 11 11 4 -11 4 -4 11 -4 -11 -11 -4 11 -4Z`" /></g>

    <!-- light beams -->
    <g><path d="M330 0 L240 560 L520 560Z" :fill="`url(#b${uid})`" opacity="0.5" /><path d="M800 0 L640 560 L960 560Z" :fill="`url(#b${uid})`" opacity="0.4" /><path d="M1270 0 L1150 560 L1450 560Z" :fill="`url(#b${uid})`" opacity="0.5" /></g>

    <!-- audience tier -->
    <rect y="236" width="1600" height="40" fill="#0a0618" opacity="0.85" />
    <g class="crowd"><g v-for="(s, i) in seats" :key="i" :style="{ animationDelay: `${(i % 7) * 0.2}s` }"><circle :cx="s.x + 9" :cy="s.row ? 262 : 252" r="9" :fill="s.c" /><rect :x="s.x - 2" :y="s.row ? 268 : 258" width="22" height="14" rx="8" :fill="s.c" /></g></g>

    <!-- screen frames: the board, the scoreboard and the clock sit inside these -->
    <g :stroke="theme.accent" stroke-width="5" fill="#070415">
      <rect x="336" y="17" width="664" height="219" rx="14" /><rect x="1032" y="17" width="552" height="179" rx="14" /><rect x="24" y="17" width="272" height="173" rx="14" />
    </g>
    <g fill="none" :stroke="theme.beam" stroke-opacity="0.5" stroke-width="2"><rect x="344" y="25" width="648" height="203" rx="10" /><rect x="1040" y="25" width="536" height="163" rx="10" /><rect x="32" y="25" width="256" height="157" rx="10" /></g>

    <!-- stage floor -->
    <path d="M0 276 H1600 V576 H0Z" :fill="`url(#f${uid})`" />
    <path d="M0 276 H1600" :stroke="theme.accent" stroke-width="3" stroke-opacity="0.7" />
    <g :stroke="theme.accent" stroke-opacity="0.12" stroke-width="2"><path d="M800 276 L-200 576 M800 276 L200 576 M800 276 L800 576 M800 276 L1400 576 M800 276 L1800 576" /><path d="M0 330 H1600 M0 400 H1600 M0 480 H1600" /></g>
    <!-- answer podium glow rings (the real, clickable podiums are drawn by the stage on top) -->
    <g fill="none" :stroke="theme.accent" stroke-opacity="0.35" stroke-width="3"><ellipse v-for="cx in [25.5, 35.8, 46.1, 56.4]" :key="cx" :cx="px(cx)" :cy="px(80, H)" rx="78" ry="16" /></g>
    <ellipse :cx="px(40.95)" :cy="px(95, H)" rx="140" ry="18" fill="#000" opacity="0.35" /><ellipse :cx="px(40.95)" :cy="px(95, H)" rx="120" ry="12" fill="none" :stroke="theme.beam" stroke-opacity="0.5" stroke-width="3" />
  </svg>

  <svg v-else class="bd" viewBox="0 0 1600 576" preserveAspectRatio="none" aria-hidden="true">
    <defs><linearGradient :id="`d${uid}`" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2b2260" /><stop offset="1" stop-color="#120c30" /></linearGradient></defs>
    <!-- contestant desks -->
    <g v-for="d in desks" :key="d.id">
      <rect :x="d.x" :y="d.y" :width="d.w" :height="H - d.y" rx="10" :fill="`url(#d${uid})`" stroke="#06030f" stroke-width="4" />
      <rect :x="d.x - 6" :y="d.y - 8" :width="d.w + 12" height="14" rx="6" :fill="theme.accent" stroke="#06030f" stroke-width="3.5" />
      
    </g>
    <!-- host lectern -->
    <g><path :d="`M${px(1.2)} ${px(86, H)} H${px(17.4)} L${px(16.4)} ${H} H${px(2.2)}Z`" fill="#2b2260" stroke="#06030f" stroke-width="4" /><rect :x="px(1.2)" :y="px(85, H)" :width="px(16.2)" height="12" rx="5" :fill="theme.accent" stroke="#06030f" stroke-width="3.5" /></g>
    <rect y="568" width="1600" height="8" fill="#06030f" />
  </svg>
</template>
<style scoped>
.bd { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
.crowd > g { animation: sway 2.6s ease-in-out infinite; transform-box: fill-box; transform-origin: bottom; }
@keyframes sway { 50% { transform: translateY(-3px); } }
@media (prefers-reduced-motion: reduce) { .crowd > g { animation: none; } }
</style>
