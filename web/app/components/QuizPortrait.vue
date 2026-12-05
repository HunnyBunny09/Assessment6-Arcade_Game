<script setup lang="ts">
import type { Mood } from '~/utils/quiz'
// The Quiz Showdown cast in one flat-vector style. The face changes only with `mood`, which the page sets from
// what the service reported (right pick, wrong pick, or nothing yet). Plain shapes only (no outside images).
const props = withDefaults(defineProps<{ who: 'you' | 'rookie' | 'professor' | 'joker' | 'host'; mood?: Mood }>(), { mood: 'neutral' })
const uid = useId()
const look = computed(() => ({
  you: { bg1: '#3de2ff', bg2: '#10305a', skin: '#e2b08c', cloth: '#1d6fb8' },
  rookie: { bg1: '#ff9a62', bg2: '#5a1f12', skin: '#f0c19a', cloth: '#f2f2f2' },
  professor: { bg1: '#8b6cff', bg2: '#1c1450', skin: '#d9a98a', cloth: '#6b4a2f' },
  joker: { bg1: '#4dffb0', bg2: '#0f4a3a', skin: '#e8b894', cloth: '#a63fd6' },
  host: { bg1: '#ffd84d', bg2: '#5a3a08', skin: '#c98e68', cloth: '#14142a' },
}[props.who]))
</script>
<template>
  <svg viewBox="0 0 160 200" role="img" :aria-label="`${who} portrait`" class="pt">
    <defs>
      <linearGradient :id="`bg${uid}`" x1="0" y1="0" x2="0.4" y2="1"><stop offset="0" :stop-color="look.bg1" /><stop offset="1" :stop-color="look.bg2" /></linearGradient>
      <radialGradient :id="`f${uid}`" cx="0.4" cy="0.35" r="0.8"><stop offset="0" :stop-color="look.skin" /><stop offset="1" :stop-color="look.skin" stop-opacity="0.82" /></radialGradient>
      <linearGradient :id="`s${uid}`" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#000" stop-opacity="0" /><stop offset="1" stop-color="#000" stop-opacity="0.3" /></linearGradient>
    </defs>
    <rect width="160" height="200" :fill="`url(#bg${uid})`" /><ellipse cx="80" cy="70" rx="62" ry="58" fill="#fff" opacity="0.12" />
    <path d="M10 200 Q12 142 80 138 Q148 142 150 200Z" :fill="look.cloth" /><path d="M10 200 Q12 142 80 138 Q148 142 150 200Z" :fill="`url(#s${uid})`" />
    <rect x="68" y="112" width="24" height="30" :fill="look.skin" /><rect x="68" y="124" width="24" height="10" fill="#000" opacity="0.15" />

    <!-- hair / headwear behind -->
    <template v-if="who === 'rookie'"><path d="M44 78 Q36 26 82 24 Q124 26 116 78 Q108 44 80 46 Q54 46 44 78Z" fill="#7a3f1c" /><path d="M58 30 l6 -12 8 10 8 -12 8 12 8 -10 6 12Z" fill="#7a3f1c" /></template>
    <template v-else-if="who === 'professor'"><path d="M42 84 Q36 34 80 30 Q124 34 118 84 Q112 52 80 50 Q48 52 42 84Z" fill="#d8d8e0" /></template>
    <template v-else-if="who === 'joker'"><path d="M50 56 Q30 40 38 8 Q52 24 70 34 Q80 6 90 34 Q108 24 122 8 Q130 40 110 56Z" fill="#ff5c8a" /><circle cx="38" cy="8" r="6" fill="#ffd84d" /><circle cx="122" cy="8" r="6" fill="#ffd84d" /><circle cx="80" cy="8" r="6" fill="#ffd84d" /><rect x="48" y="54" width="64" height="9" rx="4" fill="#3de2ff" /></template>
    <template v-else-if="who === 'host'"><path d="M46 74 Q40 28 84 26 Q124 28 114 74 Q104 40 76 42 Q56 44 46 74Z" fill="#14141f" /></template>
    <template v-else><path d="M44 78 Q40 30 80 28 Q120 30 116 78 Q106 46 80 46 Q54 46 44 78Z" fill="#2a1a10" /></template>

    <ellipse cx="80" cy="82" rx="33" ry="37" :fill="`url(#f${uid})`" /><ellipse cx="47" cy="86" rx="5" ry="9" :fill="look.skin" /><ellipse cx="113" cy="86" rx="5" ry="9" :fill="look.skin" />
    <path d="M80 100 Q86 98 84 92" fill="none" stroke="#000" stroke-opacity="0.18" stroke-width="2" stroke-linecap="round" />
    <!-- eyes -->
    <ellipse cx="67" cy="82" rx="5.5" ry="4.5" fill="#fff" /><ellipse cx="93" cy="82" rx="5.5" ry="4.5" fill="#fff" />
    <circle cx="68" cy="82.5" r="2.8" fill="#1a1020" /><circle cx="94" cy="82.5" r="2.8" fill="#1a1020" />
    <!-- brows by mood -->
    <path v-if="mood === 'wrong'" d="M58 76 L74 72 M102 76 L86 72" stroke="#2a1a10" stroke-width="3" stroke-linecap="round" />
    <path v-else-if="mood === 'right'" d="M59 72 Q67 66 75 72 M85 72 Q93 66 101 72" fill="none" stroke="#2a1a10" stroke-width="3" stroke-linecap="round" />
    <path v-else-if="who === 'professor'" d="M58 74 L75 74 M85 74 L102 74" stroke="#9a9aa8" stroke-width="3.2" stroke-linecap="round" />
    <path v-else d="M59 74 Q67 70 75 74 M85 74 Q93 70 101 74" fill="none" stroke="#2a1a10" stroke-width="3" stroke-linecap="round" />
    <!-- mouth by mood -->
    <path v-if="mood === 'wrong'" d="M68 108 Q80 100 92 108" fill="none" stroke="#7a3434" stroke-width="3" stroke-linecap="round" />
    <path v-else-if="mood === 'right' || who === 'joker' || who === 'host'" d="M66 103 Q80 118 94 103 Q80 108 66 103Z" fill="#fff" stroke="#8a3a3a" stroke-width="2" stroke-linejoin="round" />
    <path v-else-if="who === 'rookie'" d="M70 106 Q80 108 90 104" fill="none" stroke="#7a3434" stroke-width="3" stroke-linecap="round" />
    <path v-else d="M70 106 Q80 111 90 106" fill="none" stroke="#7a3434" stroke-width="3" stroke-linecap="round" />

    <!-- per character -->
    <template v-if="who === 'professor'">
      <g fill="none" stroke="#2a2a35" stroke-width="2.6"><circle cx="67" cy="82" r="10" /><circle cx="93" cy="82" r="10" /><path d="M77 82 h6" /></g>
      <path d="M58 96 Q80 124 102 96 Q96 122 80 124 Q64 122 58 96Z" fill="#d8d8e0" opacity="0.9" />
      <path d="M68 144 L80 154 L92 144 L86 160 L74 160Z" fill="#c0233d" />
    </template>
    <template v-else-if="who === 'rookie'"><path d="M118 62 q4 8 0 12 q-4 -4 0 -12Z" fill="#7fd6ff" v-if="mood !== 'right'" /><path d="M62 140 q18 14 36 0" fill="none" stroke="#cfcfcf" stroke-width="3" /><rect x="76" y="148" width="8" height="52" fill="#000" opacity="0.08" /></template>
    <template v-else-if="who === 'joker'"><circle cx="58" cy="94" r="4" fill="#ff5c8a" opacity="0.6" /><circle cx="102" cy="94" r="4" fill="#ff5c8a" opacity="0.6" /><circle cx="80" cy="92" r="5" fill="#ff5c8a" /><path d="M64 140 l16 20 16 -20" fill="#ffd84d" /></template>
    <template v-else-if="who === 'host'">
      <path d="M66 142 l14 8 14 -8 -4 14 -10 -4 -10 4Z" fill="#ff783d" /><path d="M10 200 Q12 142 66 140 L80 190 L94 140 Q148 142 150 200Z" fill="#fff" opacity="0.1" />
      <rect x="114" y="116" width="10" height="46" rx="5" fill="#2b2b3a" transform="rotate(14 118 146)" /><circle cx="122" cy="112" r="11" fill="#d6d6e6" transform="rotate(14 118 146)" />
    </template>
    <template v-else><rect x="40" y="70" width="8" height="28" rx="4" fill="#222" /><path d="M44 70 Q44 40 80 38 Q116 40 116 70" fill="none" stroke="#222" stroke-width="5" /><rect x="36" y="86" width="14" height="10" rx="4" fill="#3de2ff" /><path d="M42 96 Q46 112 62 110" fill="none" stroke="#222" stroke-width="3" /></template>
    <g v-if="mood === 'right'" fill="#ffd84d"><path d="M126 40 l3 8 8 3 -8 3 -3 8 -3 -8 -8 -3 8 -3Z" /><path d="M30 52 l2 6 6 2 -6 2 -2 6 -2 -6 -6 -2 6 -2Z" /></g>
  </svg>
</template>
<style scoped>.pt { width: 100%; height: 100%; display: block; border-radius: inherit; }</style>
