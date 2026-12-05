<script setup lang="ts">
// A futuristic quiz studio: stage floor, LED wall and sweeping spotlight beams. Decoration only.
</script>
<template>
  <svg viewBox="0 0 1200 520" preserveAspectRatio="xMidYMid slice" aria-hidden="true" class="studio">
    <defs>
      <linearGradient id="qbg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1a1050" /><stop offset="1" stop-color="#0b0a1f" /></linearGradient>
      <linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#8b6cff" stop-opacity="0.55" /><stop offset="1" stop-color="#8b6cff" stop-opacity="0" /></linearGradient>
      <linearGradient id="beam2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3de2ff" stop-opacity="0.5" /><stop offset="1" stop-color="#3de2ff" stop-opacity="0" /></linearGradient>
    </defs>
    <rect width="1200" height="520" fill="url(#qbg)" />
    <g opacity="0.5"><rect x="300" y="60" width="600" height="260" rx="14" fill="#120d3a" stroke="#4a3fb0" stroke-width="3" />
      <g stroke="#3de2ff" stroke-opacity="0.25"><path v-for="n in 11" :key="'v' + n" :d="`M${300 + n * 50} 60V320`" /><path v-for="n in 4" :key="'h' + n" :d="`M300 ${60 + n * 52}H900`" /></g></g>
    <g class="beams"><path d="M180 0 L40 520 L300 520Z" fill="url(#beam)" /><path d="M1020 0 L900 520 L1160 520Z" fill="url(#beam)" /><path d="M420 0 L260 520 L560 520Z" fill="url(#beam2)" /><path d="M780 0 L640 520 L940 520Z" fill="url(#beam2)" /></g>
    <ellipse cx="600" cy="470" rx="520" ry="46" fill="#1d1a5c" /><ellipse cx="600" cy="462" rx="520" ry="42" fill="none" stroke="#8b6cff" stroke-width="3" opacity="0.8" /><ellipse cx="600" cy="462" rx="380" ry="30" fill="none" stroke="#3de2ff" stroke-width="2" opacity="0.6" />
    <g fill="#ffd84d" opacity="0.8"><circle v-for="(p, n) in [[120, 90], [260, 140], [980, 110], [1100, 190], [60, 220], [1150, 60]]" :key="n" :cx="p[0]" :cy="p[1]" r="3" class="spark" :style="{ animationDelay: n * 0.4 + 's' }" /></g>
  </svg>
</template>
<style scoped>
.studio { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
.beams { transform-origin: 600px 0; animation: sweep 9s ease-in-out infinite alternate; } @keyframes sweep { from { transform: rotate(-3deg); } to { transform: rotate(3deg); } }
.spark { animation: tw 2.4s ease-in-out infinite; } @keyframes tw { 50% { opacity: 0.15; } }
</style>
