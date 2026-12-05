<script setup lang="ts">
// The cast of Fridge Wars, drawn in one consistent flat-vector style with soft shading. Plain shapes only (no outside images).
const props = defineProps<{ who: 'alex' | 'inspector' | 'chef' | 'nutritionist' | 'critic' }>()
const uid = useId()
const look = computed(() => ({
  alex: { bg1: '#ff9a62', bg2: '#8a2f12', skin: '#e9b48f', cloth: '#ff783d', cloth2: '#c9511c' },
  inspector: { bg1: '#4fb3a9', bg2: '#0e3a37', skin: '#e0ab86', cloth: '#1f5f5a', cloth2: '#134541' },
  chef: { bg1: '#ffb27a', bg2: '#a63f10', skin: '#c98a62', cloth: '#fbf7f0', cloth2: '#d8d0c4' },
  nutritionist: { bg1: '#b7e65a', bg2: '#2f5a1a', skin: '#d9a07c', cloth: '#f4f8ee', cloth2: '#cfdcc0' },
  critic: { bg1: '#8b8b8b', bg2: '#161616', skin: '#e8bd9b', cloth: '#151515', cloth2: '#000000' },
}[props.who]))
</script>
<template>
  <svg viewBox="0 0 160 200" role="img" :aria-label="`${who} portrait`" class="pt">
    <defs>
      <linearGradient :id="`bg${uid}`" x1="0" y1="0" x2="0.4" y2="1"><stop offset="0" :stop-color="look.bg1" /><stop offset="1" :stop-color="look.bg2" /></linearGradient>
      <radialGradient :id="`face${uid}`" cx="0.4" cy="0.35" r="0.8"><stop offset="0" :stop-color="look.skin" /><stop offset="1" :stop-color="look.skin" stop-opacity="0.82" /></radialGradient>
      <linearGradient :id="`shade${uid}`" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#000" stop-opacity="0" /><stop offset="1" stop-color="#000" stop-opacity="0.28" /></linearGradient>
    </defs>
    <rect width="160" height="200" :fill="`url(#bg${uid})`" />
    <ellipse cx="80" cy="70" rx="62" ry="58" fill="#fff" opacity="0.1" />
    <!-- shoulders -->
    <path d="M10 200 Q12 142 80 138 Q148 142 150 200Z" :fill="look.cloth" /><path d="M10 200 Q12 142 80 138 Q148 142 150 200Z" :fill="`url(#shade${uid})`" />
    <rect x="68" y="112" width="24" height="30" :fill="look.skin" /><rect x="68" y="124" width="24" height="10" fill="#000" opacity="0.15" />

    <!-- hair / hat behind the head -->
    <template v-if="who === 'nutritionist'"><circle cx="80" cy="30" r="15" fill="#4a2c18" /><path d="M46 78 Q40 30 80 28 Q120 30 114 78Z" fill="#5a3720" /></template>
    <template v-else-if="who === 'critic'"><path d="M48 76 Q46 38 80 36 Q114 38 112 76Z" fill="#d6d6d6" /></template>
    <template v-else-if="who === 'alex'"><path d="M46 70 Q44 30 82 28 Q120 30 114 70 Q100 46 70 52 Q54 56 46 70Z" fill="#3a2418" /><path d="M60 34 Q78 14 108 32 Q90 30 60 34Z" fill="#3a2418" /></template>

    <!-- head -->
    <ellipse cx="80" cy="80" rx="33" ry="38" :fill="`url(#face${uid})`" />
    <ellipse cx="47" cy="84" rx="5" ry="9" :fill="look.skin" /><ellipse cx="113" cy="84" rx="5" ry="9" :fill="look.skin" />
    <path d="M80 100 Q86 98 84 92" fill="none" stroke="#000" stroke-opacity="0.18" stroke-width="2" stroke-linecap="round" />

    <!-- eyes and brows (the critic frowns, the others smile) -->
    <ellipse cx="67" cy="80" rx="5.5" ry="4.5" fill="#fff" /><ellipse cx="93" cy="80" rx="5.5" ry="4.5" fill="#fff" />
    <circle cx="68" cy="80.5" r="2.8" fill="#1a1020" /><circle cx="94" cy="80.5" r="2.8" fill="#1a1020" />
    <path v-if="who === 'critic'" d="M58 71 L74 76 M102 71 L86 76" stroke="#222" stroke-width="3.2" stroke-linecap="round" />
    <path v-else-if="who === 'inspector'" d="M58 72 L74 73 M102 72 L86 73" stroke="#2a1a10" stroke-width="3.2" stroke-linecap="round" />
    <path v-else d="M59 72 Q67 68 75 72 M85 72 Q93 68 101 72" fill="none" stroke="#3a2418" stroke-width="3" stroke-linecap="round" />
    <path v-if="who === 'critic' || who === 'inspector'" d="M70 106 Q80 102 90 106" fill="none" stroke="#7a3434" stroke-width="3" stroke-linecap="round" />
    <path v-else d="M68 103 Q80 114 92 103 Q80 108 68 103Z" fill="#fff" stroke="#8a3a3a" stroke-width="2" stroke-linejoin="round" />

    <!-- per character -->
    <template v-if="who === 'chef'">
      <path d="M50 62 Q46 28 80 26 Q114 28 110 62 Q80 52 50 62Z" fill="#fff" /><rect x="50" y="56" width="60" height="14" rx="4" fill="#fff" /><rect x="50" y="66" width="60" height="4" fill="#d8d0c4" />
      <circle cx="62" cy="26" r="14" fill="#fff" /><circle cx="82" cy="18" r="16" fill="#fff" /><circle cx="100" cy="26" r="14" fill="#fff" />
      <path d="M58 94 Q80 120 102 94 Q96 118 80 120 Q64 118 58 94Z" fill="#2a1a10" opacity="0.8" />
      <path d="M80 140 L68 156 L80 150 L92 156Z" fill="#d62f2f" />
      <circle cx="60" cy="168" r="3" fill="#bdb5a8" /><circle cx="60" cy="184" r="3" fill="#bdb5a8" /><rect x="78" y="146" width="4" height="54" fill="#000" opacity="0.1" />
    </template>
    <template v-else-if="who === 'inspector'">
      <path d="M44 66 Q48 30 80 28 Q112 30 116 66 L124 70 L36 70Z" fill="#12312f" /><rect x="40" y="62" width="80" height="8" rx="3" fill="#0a2523" />
      <path d="M80 36 l5 10 11 1 -8 8 2 11 -10 -6 -10 6 2 -11 -8 -8 11 -1Z" fill="#ffd34d" transform="translate(0 -4) scale(0.6) translate(53 4)" />
      <path d="M62 98 Q80 94 98 98 Q96 106 80 104 Q64 106 62 98Z" fill="#3a2a20" />
      <rect x="100" y="146" width="44" height="52" rx="4" fill="#e6dccb" transform="rotate(8 120 170)" /><rect x="108" y="140" width="28" height="8" rx="2" fill="#9a8a74" transform="rotate(8 120 170)" />
      <path d="M110 160 h26 M110 168 h26 M110 176 h20" stroke="#6a5a48" stroke-width="2" transform="rotate(8 120 170)" /><path d="M118 184 l4 4 8 -8" fill="none" stroke="#2fa84f" stroke-width="3" transform="rotate(8 120 170)" />
    </template>
    <template v-else-if="who === 'nutritionist'">
      <g fill="none" stroke="#242424" stroke-width="2.6"><circle cx="67" cy="80" r="10" /><circle cx="93" cy="80" r="10" /><path d="M77 80 h6" /></g>
      <path d="M80 138 L62 200 M80 138 L98 200" stroke="#cfdcc0" stroke-width="3" /><path d="M66 140 L80 176 L94 140" fill="#3f8f3a" />
      <rect x="104" y="150" width="40" height="30" rx="5" fill="#242a24" /><rect x="107" y="153" width="34" height="24" rx="3" fill="#e9ffd0" />
      <path d="M124 172 q-8 -3 -8 -11 q9 0 8 11z M124 172 q8 -3 8 -11 q-9 0 -8 11z" fill="#4aa83a" />
    </template>
    <template v-else-if="who === 'critic'">
      <path d="M80 140 L66 150 L80 158 L94 150Z" fill="#fff" /><path d="M80 150 L74 200 L86 200Z" fill="#c0233d" /><path d="M10 200 Q12 142 66 140 L80 190 L94 140 Q148 142 150 200Z" fill="#000" opacity="0.35" />
      <path d="M60 99 Q80 108 100 99 L98 104 Q80 110 62 104Z" fill="#aaa" opacity="0.8" />
      <rect x="116" y="150" width="6" height="44" rx="2" fill="#d4af37" transform="rotate(18 119 170)" />
    </template>
    <template v-else>
      <path d="M80 140 l-10 12 10 6 10 -6z" fill="#fff" />
      <rect x="112" y="124" width="12" height="44" rx="6" fill="#2b2b2b" transform="rotate(14 118 146)" /><circle cx="122" cy="120" r="12" fill="#cfcfcf" transform="rotate(14 118 146)" /><circle cx="122" cy="120" r="12" fill="url(#none)" />
      <path d="M116 112 h12 M116 118 h12 M116 124 h12" stroke="#777" stroke-width="1.5" transform="rotate(14 118 146)" />
    </template>
  </svg>
</template>
<style scoped>.pt { width: 100%; height: 100%; display: block; border-radius: inherit; }</style>
