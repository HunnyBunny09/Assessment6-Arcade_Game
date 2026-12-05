<script setup lang="ts">
// The painted studio behind and in front of the cast. Plain SVG on a 1600 x 576 canvas, one picture per stage of the game.
// "back" is the wall, shelves and floor; "front" is the counters the characters stand behind. Nothing here is data.
export type Scene = 'studio' | 'fridge' | 'inspect' | 'cook' | 'judge'
defineProps<{ scene: Scene; layer: 'back' | 'front'; busy?: boolean }>()
const lamps = [140, 360, 580, 800, 1020, 1240, 1460]
const jars = ['#e8a24a', '#b7e65a', '#e05a4a', '#f4e6c8', '#8a5a3a', '#f2c94c']
interface Counter { x: number; w: number; face: string; top: string; trim: string }
const GOLD = { face: '#a9741a', top: '#f2b632', trim: '#ffe08a' }, TEAL = { face: '#146e67', top: '#1fa59a', trim: '#7fe3d8' }
const RED = { face: '#b8381a', top: '#f2552c', trim: '#ffb08a' }, GREEN = { face: '#3c8523', top: '#5cb83a', trim: '#b9e8a0' }
const WINE = { face: '#5a1024', top: '#8c1d3a', trim: '#e3b341' }, GREY = { face: '#4d5961', top: '#8d99a2', trim: '#cdd6dc' }
const COUNTERS: Record<Scene, Counter[]> = {
  studio: [{ x: 196, w: 250, ...GOLD }, { x: 476, w: 250, ...TEAL }, { x: 734, w: 276, ...RED }, { x: 1020, w: 250, ...GREEN }, { x: 1282, w: 318, ...WINE }],
  fridge: [{ x: 1090, w: 510, ...GREY }],
  inspect: [{ x: 70, w: 260, ...TEAL }, { x: 540, w: 1060, ...TEAL }],
  cook: [{ x: 70, w: 250, ...GOLD }, { x: 470, w: 340, ...RED }, { x: 930, w: 260, ...GREEN }, { x: 1290, w: 310, ...WINE }],
  judge: [{ x: 70, w: 240, ...GREEN }, { x: 370, w: 230, ...RED }, { x: 880, w: 720, ...WINE }],
}
const heads = Array.from({ length: 13 }, (_, i) => ({ x: 30 + i * 66 + (i % 3) * 8, y: 556 + (i % 2) * 8, r: 24 + (i % 3) * 3 }))
</script>
<template>
  <svg viewBox="0 0 1600 576" preserveAspectRatio="none" class="bd" aria-hidden="true" focusable="false">
    <defs>
      <linearGradient id="kb-w-studio" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4a3329" /><stop offset="1" stop-color="#2a1d18" /></linearGradient>
      <linearGradient id="kb-w-fridge" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3b4b50" /><stop offset="1" stop-color="#1f2a2e" /></linearGradient>
      <linearGradient id="kb-w-inspect" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1f5f5a" /><stop offset="1" stop-color="#0f2f2d" /></linearGradient>
      <linearGradient id="kb-w-cook" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6a3320" /><stop offset="1" stop-color="#2d1710" /></linearGradient>
      <linearGradient id="kb-w-judge" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a1020" /><stop offset="1" stop-color="#0e0509" /></linearGradient>
      <linearGradient id="kb-floor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6e4b31" /><stop offset="1" stop-color="#33200f" /></linearGradient>
      <linearGradient id="kb-floor-dark" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2a1018" /><stop offset="1" stop-color="#0b0407" /></linearGradient>
      <linearGradient id="kb-cone" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff3cf" stop-opacity="0.34" /><stop offset="1" stop-color="#fff3cf" stop-opacity="0" /></linearGradient>
      <radialGradient id="kb-pool" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#ffe9b0" stop-opacity="0.5" /><stop offset="1" stop-color="#ffe9b0" stop-opacity="0" /></radialGradient>
      <linearGradient id="kb-steel" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#e3e8ec" /><stop offset="0.5" stop-color="#a9b2ba" /><stop offset="1" stop-color="#d2d8dd" /></linearGradient>
      <linearGradient id="kb-fridgeglow" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f4fbff" /><stop offset="1" stop-color="#bfdce8" /></linearGradient>
      <pattern id="kb-tile" width="64" height="32" patternUnits="userSpaceOnUse"><path d="M0 .5H64M0 16.5H64M.5 0V16.5M32.5 16.5V32.5" stroke="#000" stroke-opacity="0.2" fill="none" /></pattern>
      <pattern id="kb-plank" width="200" height="44" patternUnits="userSpaceOnUse"><path d="M0 .5H200M60 0V22M150 22V44M0 22.5H200" stroke="#000" stroke-opacity="0.22" fill="none" /></pattern>
    </defs>

    <!-- ===================== BACK LAYER ===================== -->
    <template v-if="layer === 'back'">
      <rect width="1600" height="402" :fill="`url(#kb-w-${scene})`" />
      <rect v-if="scene !== 'judge'" width="1600" height="402" fill="url(#kb-tile)" />
      <rect y="400" width="1600" height="176" :fill="scene === 'judge' ? 'url(#kb-floor-dark)' : 'url(#kb-floor)'" />
      <rect v-if="scene !== 'judge'" y="400" width="1600" height="176" fill="url(#kb-plank)" />
      <rect y="396" width="1600" height="8" fill="#000" opacity="0.35" />
      <!-- light rig -->
      <rect y="14" width="1600" height="12" fill="#150f0d" />
      <g v-for="x in lamps" :key="x">
        <polygon :points="`${x - 16},28 ${x + 16},28 ${x + 150},${scene === 'judge' ? 470 : 420} ${x - 150},${scene === 'judge' ? 470 : 420}`" fill="url(#kb-cone)" />
        <path :d="`M${x - 22} 26 L${x - 14} 44 H${x + 14} L${x + 22} 26Z`" fill="#241a16" stroke="#000" stroke-width="3" /><ellipse :cx="x" cy="44" rx="14" ry="4" fill="#ffe9a8" />
      </g>

      <!-- ---- the full studio ---- -->
      <template v-if="scene === 'studio'">
        <g stroke="#1c0f12" stroke-width="4" stroke-linejoin="round">
          <!-- shelves -->
          <g v-for="(sx, si) in [190, 1120]" :key="si">
            <rect :x="sx" y="116" width="330" height="9" rx="3" fill="#7a5336" /><rect :x="sx" y="196" width="330" height="9" rx="3" fill="#7a5336" />
            <g v-for="n in 7" :key="n"><rect :x="sx + 12 + (n - 1) * 44" y="84" width="30" height="32" rx="8" :fill="jars[(n + si) % 6]" /><rect :x="sx + 16 + (n - 1) * 44" y="76" width="22" height="9" rx="3" fill="#d8d0c2" /></g>
            <g v-for="n in 5" :key="'p' + n"><ellipse :cx="sx + 30 + (n - 1) * 62" cy="190" rx="26" ry="7" fill="#f3efe6" /><ellipse :cx="sx + 30 + (n - 1) * 62" cy="184" rx="26" ry="7" fill="#e5dfd2" /></g>
          </g>
          <!-- pan rail -->
          <path d="M190 236 H520" stroke="#2a1d18" stroke-width="7" />
          <g fill="#3a3a42"><g v-for="(px, pi) in [220, 290, 370, 450]" :key="pi"><path :d="`M${px} 238 V${262 + (pi % 2) * 14}`" stroke="#2a1d18" stroke-width="5" /><circle :cx="px" :cy="290 + (pi % 2) * 14" r="26" /><circle :cx="px" :cy="290 + (pi % 2) * 14" r="17" fill="#2a2a31" stroke="none" /></g></g>
          <path d="M1120 236 H1450" stroke="#2a1d18" stroke-width="7" />
          <g fill="#c9ced6"><g v-for="(lx, li) in [1150, 1210, 1270, 1340, 1400]" :key="li"><path :d="`M${lx} 238 V280`" stroke="#2a1d18" stroke-width="5" /><ellipse :cx="lx" cy="296" rx="13" ry="17" /></g></g>
          <!-- back counter -->
          <rect x="160" y="326" width="1440" height="76" fill="#5b4033" /><rect x="160" y="316" width="1440" height="14" rx="4" fill="#8d6a52" />
          <path d="M160 360 H1600" stroke="#000" stroke-opacity="0.25" stroke-width="3" /><path d="M420 330 V400 M700 330 V400 M980 330 V400 M1260 330 V400" stroke="#000" stroke-opacity="0.22" stroke-width="3" />
          <!-- challenge board -->
          <rect x="650" y="12" width="444" height="168" rx="14" fill="#7a5336" />
          <rect x="664" y="26" width="416" height="140" rx="8" fill="#1f3a2d" />
          <g fill="none" stroke="#f1ead6" stroke-opacity="0.9" stroke-width="3.5" stroke-linecap="round"><path d="M700 64 H1044" stroke-width="5" /><path d="M700 100 H940 M700 126 H1010 M700 148 H900" stroke-opacity="0.55" /></g>
          <path d="M1010 92 l10 22 24 3 -18 16 5 24 -21 -12 -21 12 5 -24 -18 -16 24 -3Z" fill="#f2b632" stroke-width="3" transform="translate(0 -6) scale(0.75) translate(340 20)" />
        </g>
        <!-- fridge -->
        <g stroke="#1c0f12" stroke-width="4.5" stroke-linejoin="round">
          <rect x="6" y="36" width="172" height="440" rx="16" fill="url(#kb-steel)" />
          <path d="M6 200 H178" stroke-width="4" /><rect x="146" y="70" width="12" height="96" rx="6" fill="#59616a" /><rect x="146" y="226" width="12" height="150" rx="6" fill="#59616a" />
          <rect x="30" y="86" width="40" height="30" fill="#fff3a0" transform="rotate(-4 50 100)" /><rect x="68" y="240" width="30" height="36" fill="#9fe3b0" transform="rotate(5 80 258)" /><circle cx="52" cy="300" r="10" fill="#e0402f" />
          <rect x="30" y="10" width="124" height="24" rx="8" fill="#f2552c" /><path d="M54 22 H130" stroke="#fff" stroke-width="5" stroke-linecap="round" />
        </g>
        <ellipse cx="92" cy="470" rx="100" ry="12" fill="#bfeaff" opacity="0.18" />
      </template>

      <!-- ---- inside the open fridge ---- -->
      <template v-else-if="scene === 'fridge'">
        <g stroke="#1c0f12" stroke-width="5" stroke-linejoin="round">
          <rect x="12" y="20" width="1010" height="520" rx="22" fill="url(#kb-steel)" />
          <rect x="34" y="40" width="966" height="480" rx="10" fill="url(#kb-fridgeglow)" />
          <path d="M1022 30 L1092 52 V510 L1022 536Z" fill="#9aa4ac" /><rect x="1052" y="240" width="10" height="90" rx="5" fill="#59616a" />
        </g>
        <g fill="#9fb4bd" stroke="#1c0f12" stroke-width="4"><rect v-for="y in [138, 235, 332, 429]" :key="y" x="34" :y="y" width="966" height="12" rx="4" /></g>
        <rect x="34" y="40" width="966" height="480" fill="#fff" opacity="0.08" />
        <g fill="#cfe6ee" opacity="0.7"><ellipse cx="500" cy="530" rx="520" ry="10" /></g>
      </template>

      <!-- ---- the inspection room ---- -->
      <template v-else-if="scene === 'inspect'">
        <g stroke="#1c0f12" stroke-width="4" stroke-linejoin="round">
          <rect x="120" y="60" width="300" height="170" rx="12" fill="#143f3c" /><rect x="136" y="76" width="268" height="138" rx="6" fill="#0c2a27" />
          <path d="M156 108 H340 M156 134 H300 M156 160 H350 M156 186 H280" stroke="#7fe3d8" stroke-width="4" fill="none" stroke-linecap="round" stroke-opacity="0.8" />
          <rect x="1180" y="70" width="330" height="150" rx="10" fill="#e8e0cf" /><path d="M1204 100 H1486 M1204 132 H1486 M1204 164 H1420 M1204 196 H1360" stroke="#7a6a52" stroke-width="4" fill="none" />
          <circle cx="1260" cy="48" r="20" fill="#f2f2f2" /><path d="M1260 48 V36 M1260 48 L1270 54" stroke="#222" stroke-width="3" fill="none" />
          <rect x="560" y="300" width="1040" height="102" fill="#164a47" /><rect x="560" y="290" width="1040" height="14" rx="4" fill="#2c7f78" />
        </g>
      </template>

      <!-- ---- the cooking line ---- -->
      <template v-else-if="scene === 'cook'">
        <g stroke="#1c0f12" stroke-width="4" stroke-linejoin="round">
          <path d="M560 40 H1040 L1100 190 H500Z" fill="url(#kb-steel)" /><rect x="520" y="190" width="560" height="22" rx="6" fill="#59616a" />
          <g fill="#3a3a42"><g v-for="(px, pi) in [180, 250, 320, 1230, 1310, 1390, 1470]" :key="pi"><path :d="`M${px} 20 V${70 + (pi % 3) * 14}`" stroke="#2a1d18" stroke-width="5" /><circle :cx="px" :cy="100 + (pi % 3) * 14" r="26" /><circle :cx="px" :cy="100 + (pi % 3) * 14" r="17" fill="#2a2a31" stroke="none" /></g></g>
          <rect x="120" y="260" width="400" height="14" rx="4" fill="#9a6a44" /><rect x="1090" y="260" width="400" height="14" rx="4" fill="#9a6a44" />
          <g v-for="(sx, si) in [140, 1110]" :key="si"><g v-for="n in 6" :key="n"><rect :x="sx + (n - 1) * 62" y="224" width="40" height="36" rx="9" :fill="jars[(n + si) % 6]" /><rect :x="sx + 5 + (n - 1) * 62" y="214" width="30" height="11" rx="3" fill="#d8d0c2" /></g></g>
          <rect x="160" y="326" width="1440" height="76" fill="#5b4033" /><rect x="160" y="316" width="1440" height="14" rx="4" fill="#8d6a52" />
        </g>
      </template>

      <!-- ---- the judging arena ---- -->
      <template v-else>
        <g stroke="#000" stroke-width="4">
          <path d="M0 0 H300 Q250 200 290 402 H0Z" fill="#5a1024" /><path d="M1300 0 H1600 V402 H1310 Q1350 200 1300 0Z" fill="#5a1024" />
          <path d="M40 0 Q70 200 50 402 M110 0 Q140 200 120 402 M180 0 Q210 200 190 402 M1420 0 Q1450 200 1430 402 M1490 0 Q1520 200 1500 402 M1560 0 Q1590 200 1570 402" stroke="#000" stroke-opacity="0.35" fill="none" />
          <rect x="420" y="70" width="760" height="260" rx="16" fill="#12060b" stroke="#e3b341" stroke-width="5" />
          <rect x="440" y="90" width="720" height="220" rx="8" fill="#220a14" />
        </g>
        <g fill="#e3b341" opacity="0.9"><path d="M800 112 l11 24 26 3 -19 18 5 26 -23 -13 -23 13 5 -26 -19 -18 26 -3Z" /></g>
        <path d="M520 262 H1080" stroke="#e3b341" stroke-opacity="0.6" stroke-width="4" stroke-linecap="round" /><path d="M600 288 H1000" stroke="#e3b341" stroke-opacity="0.35" stroke-width="3" stroke-linecap="round" />
      </template>

      <!-- a pool of light under each station, so the floor feels lit -->
      <g v-if="scene !== 'fridge'"><ellipse v-for="x in [320, 600, 872, 1144, 1440]" :key="x" :cx="x" cy="520" rx="180" ry="38" fill="url(#kb-pool)" /></g>
    </template>

    <!-- ===================== FRONT LAYER ===================== -->
    <template v-else>
      <g stroke="#1c0f12" stroke-width="4" stroke-linejoin="round">
        <!-- the long steel counter in the inspection room has a deeper top for the three trays -->
        <template v-if="scene === 'inspect'">
          <rect x="540" y="404" width="1060" height="64" fill="#2c8f87" /><rect x="540" y="404" width="1060" height="64" fill="#fff" opacity="0.06" />
          <rect x="620" y="412" width="280" height="50" rx="10" fill="#14562c" stroke="#b7e65a" stroke-width="5" /><rect x="930" y="412" width="280" height="50" rx="10" fill="#6a2018" stroke="#ff6b5a" stroke-width="5" /><rect x="1240" y="412" width="280" height="50" rx="10" fill="#6a4a14" stroke="#ffc15a" stroke-width="5" />
        </template>
        <g v-for="(c, i) in COUNTERS[scene]" :key="i">
          <rect :x="c.x" y="466" :width="c.w" height="120" :fill="c.face" /><rect :x="c.x - 6" y="454" :width="c.w + 12" height="16" rx="5" :fill="c.top" />
          <rect :x="c.x + 8" y="486" :width="c.w - 16" height="8" rx="3" :fill="c.trim" opacity="0.85" stroke="none" />
          <path :d="`M${c.x + c.w * 0.33} 500 V576 M${c.x + c.w * 0.66} 500 V576`" stroke="#000" stroke-opacity="0.28" stroke-width="3" /><rect :x="c.x" y="466" :width="c.w" height="120" fill="#fff" opacity="0.05" stroke="none" />
        </g>
        <!-- what sits on the counters -->
        <template v-if="scene === 'studio'">
          <path d="M262 454 V398" stroke="#2b2b33" stroke-width="5" /><circle cx="262" cy="390" r="11" fill="#9aa0aa" /><rect x="372" y="440" width="54" height="14" fill="#fff" /><rect x="380" y="432" width="48" height="12" fill="#f4efe2" />
          <g><circle cx="572" cy="438" r="18" fill="#c9ced6" /><path d="M572 438 L584 428" stroke="#222" stroke-width="3" /><rect x="640" y="444" width="52" height="10" rx="3" fill="#8e7b5e" /><circle cx="688" cy="448" r="9" fill="#d6b24a" /></g>
          <g><ellipse cx="800" cy="448" rx="30" ry="8" fill="#2b2b33" /><ellipse cx="888" cy="448" rx="30" ry="8" fill="#2b2b33" /><rect x="930" y="418" width="56" height="36" rx="6" fill="#59616a" /><ellipse cx="958" cy="418" rx="28" ry="7" fill="#9aa4ac" /><rect x="760" y="436" width="42" height="14" rx="4" fill="#b8793e" /><circle cx="782" cy="430" r="9" fill="#e0402f" /></g>
          <g><ellipse cx="1190" cy="446" rx="30" ry="9" fill="#f3efe6" /><circle cx="1180" cy="436" r="9" fill="#e05a4a" /><circle cx="1198" cy="434" r="9" fill="#f2c94c" /><rect x="1060" y="430" width="52" height="24" rx="4" fill="#2c3a2c" /><path d="M1230 454 V424 M1230 424 Q1210 408 1218 392 M1230 424 Q1250 410 1244 394" stroke="#2f7a1e" stroke-width="6" fill="none" stroke-linecap="round" /></g>
          <g><rect x="1330" y="428" width="22" height="26" rx="5" fill="#cfe9f4" opacity="0.85" /><rect x="1366" y="428" width="22" height="26" rx="5" fill="#cfe9f4" opacity="0.85" /><circle cx="1500" cy="440" r="14" fill="#e3b341" /><rect x="1485" y="448" width="30" height="8" rx="3" fill="#e3b341" /></g>
        </template>
        <template v-else-if="scene === 'fridge'"><g><ellipse cx="1300" cy="448" rx="60" ry="10" fill="#bfeaff" opacity="0.5" /><rect x="1240" y="410" width="120" height="40" rx="10" fill="#c98a4a" /><path d="M1250 410 Q1300 372 1350 410" fill="none" stroke="#8a5a30" stroke-width="6" /></g></template>
        <template v-else-if="scene === 'cook'">
          <g><ellipse cx="560" cy="448" rx="34" ry="9" fill="#2b2b33" /><ellipse cx="700" cy="448" rx="34" ry="9" fill="#2b2b33" /><rect x="626" y="400" width="64" height="48" rx="8" fill="#59616a" /><ellipse cx="658" cy="400" rx="32" ry="8" fill="#9aa4ac" /></g>
          <g v-if="busy" class="flames"><path d="M544 446 q6 -22 14 0 q8 -18 14 0 q-14 8 -28 0Z" fill="#ffb02e" /><path d="M684 446 q6 -22 14 0 q8 -18 14 0 q-14 8 -28 0Z" fill="#ffb02e" style="animation-delay:.2s" /></g>
          <g v-if="busy" class="steam" fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round" stroke-opacity="0.55"><path d="M646 392 q-12 -22 0 -40 t0 -36" /><path d="M672 392 q-12 -22 0 -40 t0 -36" style="animation-delay:.6s" /></g>
          <g><ellipse cx="1060" cy="446" rx="26" ry="8" fill="#f3efe6" /><rect x="1000" y="424" width="44" height="28" rx="4" fill="#2c3a2c" /><rect x="1004" y="428" width="36" height="20" rx="2" fill="#d9f6c9" /></g>
          <g><ellipse cx="1460" cy="446" rx="44" ry="10" fill="#f3efe6" /><path d="M1424 446 Q1460 392 1496 446Z" fill="#c9ced6" /><circle cx="1460" cy="392" r="7" fill="#c9ced6" /></g>
        </template>
        <template v-else-if="scene === 'inspect'"><g><circle cx="200" cy="438" r="18" fill="#c9ced6" /><rect x="236" y="440" width="64" height="12" rx="3" fill="#8e7b5e" /></g></template>
        <template v-else>
          <g><ellipse cx="1056" cy="454" rx="64" ry="12" fill="#e3b341" /><rect x="1046" y="446" width="20" height="14" fill="#c99a2a" /></g>
          <g v-for="(px, pi) in [1260, 1330, 1400]" :key="pi"><rect :x="px" y="418" width="38" height="36" rx="5" fill="#f4efe2" /><rect :x="px + 16" y="450" width="6" height="8" fill="#8a7a62" /></g>
          <g fill="#cfe9f4" opacity="0.85"><rect x="1480" y="428" width="22" height="26" rx="5" /><rect x="1520" y="428" width="22" height="26" rx="5" /></g>
          <rect x="880" y="454" width="720" height="14" fill="#f4efe2" /><path d="M880 468 H1600" stroke="#e3b341" stroke-width="5" />
          <g fill="#07030a" stroke="none"><circle v-for="(h, i) in heads" :key="i" :cx="h.x" :cy="h.y" :r="h.r" /></g>
        </template>
      </g>
    </template>
  </svg>
</template>
<style scoped>
.bd { position: absolute; inset: 0; width: 100%; height: 100%; display: block; pointer-events: none; }
.flames path { transform-box: fill-box; transform-origin: 50% 100%; animation: flick 0.5s ease-in-out infinite alternate; }
.steam path { animation: rise 2.4s ease-in-out infinite; }
@keyframes flick { from { transform: scale(1, 0.8); } to { transform: scale(1.15, 1.2); } }
@keyframes rise { 0% { opacity: 0; transform: translateY(10px); } 40% { opacity: 1; } 100% { opacity: 0; transform: translateY(-24px); } }
@media (prefers-reduced-motion: reduce) { .flames path, .steam path { animation: none; } }
</style>
