<script setup lang="ts">
// One member of the Quiz Showdown cast, drawn as a layered 2D cartoon (plain SVG, no outside images, no 3D).
// All four share one template (big head, thick outline, two-tone shading); hair, outfit, props and habits make them
// different. The mood only changes how the SVG moves. It never changes a result and never shows an answer.
import { QCAST, qFaceFor, type QCastId, type QMood } from '~/utils/qcast'

const props = defineProps<{ who: QCastId; mood: QMood }>()
const uid = useId()
const face = computed(() => qFaceFor(props.who, props.mood))
const info = computed(() => QCAST[props.who])

interface Look { skin: string; skin2: string; hair: string; cloth: string; cloth2: string; pants: string; shoes: string; w: number; my: number; brow: number }
const LOOKS: Record<QCastId, Look> = {
  host: { skin: '#d9a074', skin2: '#b97f55', hair: '#2a1a14', cloth: '#ffd84d', cloth2: '#e0a91c', pants: '#1b1330', shoes: '#0e0a18', w: 1.04, my: 0, brow: 7 },
  rookie: { skin: '#f4cfab', skin2: '#d9a982', hair: '#7a4326', cloth: '#ff7a59', cloth2: '#d4502f', pants: '#34495e', shoes: '#f4f7f1', w: 0.86, my: 2, brow: 6 },
  professor: { skin: '#eac3a0', skin2: '#c99c78', hair: '#c8ccd2', cloth: '#2ab8d4', cloth2: '#1b8aa3', pants: '#2c2a36', shoes: '#241812', w: 1.02, my: 0, brow: 8 },
  joker: { skin: '#e7b58c', skin2: '#c68e65', hair: '#ff8a3d', cloth: '#ff5cc8', cloth2: '#c2379b', pants: '#2fb89c', shoes: '#ffd84d', w: 1.1, my: 2, brow: 8 },
}
const look = computed(() => LOOKS[props.who])
const INK = '#1a1030'
const sx = computed(() => ({ L: 150 - 66 * look.value.w, R: 150 + 66 * look.value.w }))

const POSES = {
  rest: { L: [8, 4], R: [-8, -4] }, up: { L: [8, 4], R: [-100, -80] }, both: { L: [100, 80], R: [-100, -80] },
  point: { L: [8, 4], R: [-95, -5] }, cross: { L: [-20, -70], R: [20, 70] }, chin: { L: [8, 4], R: [-55, -130] },
} as const
const pose = computed(() => (face.value.arm === 'up' && ['hop', 'bounce', 'jump'].includes(face.value.motion) ? POSES.both : POSES[face.value.arm]))
const arms = computed(() => (['L', 'R'] as const).map((k) => ({ k, x: sx.value[k], a1: pose.value[k][0], a2: pose.value[k][1] })))

const eyes = [121, 179]
const lidShift = computed(() => 36 * face.value.lid)
const pupilR = computed(() => (props.mood === 'surprised' ? 5.5 : props.mood === 'excited' || props.who === 'rookie' ? 9 : 8))
const browStyle = (ex: number, b: readonly number[]) => ({ transform: `translateY(${b[0]}px) rotate(${b[1]}deg)`, transformOrigin: `${ex}px 111px` })
const delay = computed(() => `${-(props.who.length * 1.37) % 5}s`)
const armFill = computed(() => look.value.cloth)
</script>
<template>
  <svg viewBox="0 0 300 440" class="cast" :class="[`m-${face.motion}`, `who-${who}`]" role="img" :aria-label="`${info.name}, ${mood}`" overflow="visible">
    <defs><clipPath v-for="(ex, i) in eyes" :id="`eye${uid}${i}`"><ellipse :cx="ex" cy="140" rx="15" :ry="mood === 'surprised' ? 21 : 18" /></clipPath></defs>
    <ellipse cx="150" cy="432" rx="84" ry="9" fill="#000" opacity="0.28" />
    <g class="body" :style="{ transformOrigin: '150px 430px' }">
      <!-- legs and shoes -->
      <g :stroke="INK" stroke-width="4" stroke-linejoin="round">
        <rect x="113" y="338" width="34" height="76" rx="13" :fill="look.pants" /><rect x="153" y="338" width="34" height="76" rx="13" :fill="look.pants" />
        <ellipse cx="126" cy="418" rx="24" ry="11" :fill="look.shoes" /><ellipse cx="174" cy="418" rx="24" ry="11" :fill="look.shoes" />
      </g>
      <path v-if="who === 'joker'" d="M113 360 h34 M153 380 h34" stroke="#ffd84d" stroke-width="9" opacity="0.9" />

      <!-- torso and outfit -->
      <g :transform="`translate(150 0) scale(${look.w} 1) translate(-150 0)`" :stroke="INK" stroke-width="4" stroke-linejoin="round" stroke-linecap="round">
        <rect x="132" y="196" width="36" height="46" :fill="look.skin2" />
        <path d="M82 236 Q150 212 218 236 Q234 292 228 350 Q150 366 72 350 Q66 292 82 236Z" :fill="look.cloth" />
        <path d="M150 238 Q198 232 218 236 Q234 292 228 350 Q190 358 170 358 Q196 300 150 238Z" fill="#000" opacity="0.14" stroke="none" />
        <template v-if="who === 'host'">
          <path d="M150 238 L120 236 L136 300 L150 270Z M150 238 L180 236 L164 300 L150 270Z" fill="#1b1330" />
          <path d="M120 236 L96 262 L126 304 L136 300Z M180 236 L204 262 L174 304 L164 300Z" :fill="look.cloth2" />
          <path d="M126 248 L150 258 L174 248 L174 270 L150 262 L126 270Z" fill="#e0402f" /><circle cx="150" cy="259" r="6" fill="#b92c1e" />
          <g stroke="none" fill="#fff6d0" opacity="0.85"><circle cx="100" cy="300" r="3.5" /><circle cx="116" cy="328" r="3.5" /><circle cx="196" cy="312" r="3.5" /><circle cx="210" cy="288" r="3.5" /><circle cx="94" cy="270" r="3" /><circle cx="206" cy="264" r="3" /></g>
          <path d="M200 300 L208 306 L214 296Z" fill="#e0402f" stroke-width="2.5" />
        </template>
        <template v-else-if="who === 'rookie'">
          <path d="M120 236 Q150 262 180 236 L186 252 Q150 284 114 252Z" :fill="look.cloth2" />
          <path d="M138 252 L136 292 M162 252 L164 292" fill="none" stroke-width="3" /><circle cx="136" cy="296" r="3" fill="#fff" /><circle cx="164" cy="296" r="3" fill="#fff" />
          <path d="M104 318 Q150 304 196 318 L204 352 Q150 364 96 352Z" :fill="look.cloth2" /><rect x="132" y="262" width="36" height="22" rx="4" fill="#fff" stroke-width="3" /><text x="150" y="279" text-anchor="middle" font-size="16" font-weight="900" fill="#d4502f" stroke="none" font-family="system-ui,sans-serif">?</text>
        </template>
        <template v-else-if="who === 'professor'">
          <path d="M150 238 L128 236 L140 270 L150 252Z M150 238 L172 236 L160 270 L150 252Z" fill="#fff" />
          <path d="M150 252 L140 270 L150 354 L160 270Z" fill="#7a5a3a" />
          <path d="M150 238 L150 354" stroke-width="3" /><path d="M122 236 L100 262 L128 292 L138 272Z M178 236 L200 262 L172 292 L162 272Z" :fill="look.cloth2" />
          <g fill="#3a2a20" stroke-width="2.5"><circle cx="140" cy="300" r="5" /><circle cx="160" cy="300" r="5" /><circle cx="141" cy="326" r="5" /><circle cx="159" cy="326" r="5" /></g>
          <rect x="96" y="294" width="24" height="26" rx="6" fill="#8a6a3a" stroke-width="3" transform="rotate(8 108 306)" /><path d="M126 244 l8 -4 -2 8Z M174 244 l-8 -4 2 8Z" fill="#c2392b" stroke-width="2" />
        </template>
        <template v-else>
          <path d="M82 236 L150 262 L150 356 L72 350 Q66 292 82 236Z" fill="#ffd84d" />
          <path d="M150 262 L218 236 Q234 292 228 350 L150 356Z" fill="#3de2ff" />
          <path d="M82 292 L150 310 L222 290 M74 330 L150 340 L226 328" fill="none" stroke-width="3" />
          <g stroke-width="2.5"><circle cx="106" cy="272" r="9" fill="#fff" /><circle cx="196" cy="318" r="9" fill="#ff5cc8" /><rect x="102" y="322" width="20" height="16" rx="3" fill="#7cd959" /></g>
          <path d="M118 238 L150 276 L182 238 L174 232 L150 252 L126 232Z" fill="#fff" stroke-width="3" /><circle cx="150" cy="282" r="7" fill="#e0402f" stroke-width="3" /><circle cx="150" cy="306" r="7" fill="#ffd84d" stroke-width="3" />
        </template>
      </g>

      <!-- arms: an upper arm and a forearm that bend, so every pose moves -->
      <g v-for="a in arms" :key="a.k" class="arm" :style="{ transform: `rotate(${a.a1}deg)`, transformOrigin: `${a.x}px 248px` }">
        <line :x1="a.x" y1="248" :x2="a.x" y2="302" :stroke="INK" stroke-width="31" stroke-linecap="round" />
        <line :x1="a.x" y1="248" :x2="a.x" y2="302" :stroke="armFill" stroke-width="23" stroke-linecap="round" />
        <g class="fore" :style="{ transform: `rotate(${a.a2}deg)`, transformOrigin: `${a.x}px 302px` }">
          <template v-if="a.k === 'R' && who === 'host'"><g><rect :x="a.x - 4" y="350" width="8" height="34" rx="4" fill="#2b2b33" :stroke="INK" stroke-width="3" /><circle :cx="a.x" cy="396" r="14" fill="#ff5c8a" :stroke="INK" stroke-width="3" /><path :d="`M${a.x - 9} 390 H${a.x + 9} M${a.x - 10} 396 H${a.x + 10} M${a.x - 9} 402 H${a.x + 9}`" stroke="#8a2147" stroke-width="2" /></g></template>
          <template v-else-if="a.k === 'L' && who === 'host'"><g><rect :x="a.x - 20" y="352" width="40" height="52" rx="5" fill="#241a4a" :stroke="INK" stroke-width="3.5" /><rect :x="a.x - 15" y="358" width="30" height="34" rx="2" fill="#3de2ff" /><path :d="`M${a.x - 9} 368 h18 M${a.x - 9} 376 h18 M${a.x - 9} 384 h10`" stroke="#0b0a1f" stroke-width="2.5" /></g></template>
          <template v-else-if="a.k === 'L' && who === 'professor'"><g><rect :x="a.x - 26" y="350" width="52" height="64" rx="5" fill="#9b2f2f" :stroke="INK" stroke-width="3.5" /><rect :x="a.x - 20" y="356" width="40" height="52" rx="2" fill="#f3e6c8" /><path :d="`M${a.x - 12} 370 h24 M${a.x - 12} 380 h24 M${a.x - 12} 390 h16`" stroke="#7a6a52" stroke-width="2.5" /></g></template>
          <template v-else-if="a.k === 'R' && who === 'rookie'"><g><rect :x="a.x - 3" y="354" width="6" height="36" rx="3" fill="#f2c53b" :stroke="INK" stroke-width="3" /><path :d="`M${a.x - 3} 390 L${a.x} 400 L${a.x + 3} 390Z`" fill="#e9c4a0" :stroke="INK" stroke-width="2" /></g></template>
          <template v-else-if="a.k === 'R' && who === 'joker'"><g><rect :x="a.x - 3" y="352" width="6" height="44" rx="3" fill="#7a4326" :stroke="INK" stroke-width="3" /><circle :cx="a.x" cy="404" r="13" fill="#ffd84d" :stroke="INK" stroke-width="3" /><path :d="`M${a.x - 7} 400 l14 8 M${a.x + 7} 400 l-14 8`" stroke="#e0402f" stroke-width="3" /></g></template>
          <line :x1="a.x" y1="302" :x2="a.x" y2="346" :stroke="INK" stroke-width="29" stroke-linecap="round" />
          <line :x1="a.x" y1="302" :x2="a.x" y2="346" :stroke="armFill" stroke-width="21" stroke-linecap="round" />
          <rect :x="a.x - 14" y="334" width="28" height="9" rx="4" :fill="look.cloth2" :stroke="INK" stroke-width="3" />
          <circle :cx="a.x" cy="356" r="13" :fill="look.skin" :stroke="INK" stroke-width="3.5" />
          <path v-if="face.arm === 'point' && a.k === 'R'" :d="`M${a.x} 366 L${a.x} 392`" :stroke="INK" stroke-width="12" stroke-linecap="round" />
          <path v-if="face.arm === 'point' && a.k === 'R'" :d="`M${a.x} 366 L${a.x} 392`" :stroke="look.skin" stroke-width="6" stroke-linecap="round" />
        </g>
        <circle :cx="a.x" cy="248" r="15" :fill="armFill" :stroke="INK" stroke-width="3.5" />
      </g>

      <!-- head -->
      <g class="head" :style="{ transformOrigin: '150px 200px' }" :stroke="INK" stroke-linejoin="round" stroke-linecap="round">
        <template v-if="who === 'host'"><path d="M80 130 C64 56 120 24 176 36 C226 48 242 96 220 132 C206 96 180 84 150 86 C120 86 96 98 80 130Z" :fill="look.hair" stroke-width="4" /></template>
        <template v-else-if="who === 'professor'"><path d="M82 146 C70 96 96 66 150 66 C204 66 230 96 218 146 C210 120 200 104 150 100 C100 104 90 120 82 146Z" :fill="look.hair" stroke-width="4" /></template>
        <template v-else-if="who === 'joker'"><circle cx="82" cy="104" r="22" :fill="look.hair" stroke-width="4" /><circle cx="218" cy="104" r="22" :fill="look.hair" stroke-width="4" /><circle cx="108" cy="72" r="24" :fill="look.hair" stroke-width="4" /><circle cx="192" cy="72" r="24" :fill="look.hair" stroke-width="4" /><circle cx="150" cy="60" r="26" :fill="look.hair" stroke-width="4" /></template>
        <template v-else><path d="M84 140 C74 90 104 70 150 70 C196 70 226 90 216 140Z" :fill="look.hair" stroke-width="4" /></template>

        <circle cx="86" cy="146" r="13" :fill="look.skin" stroke-width="3.5" /><circle cx="214" cy="146" r="13" :fill="look.skin" stroke-width="3.5" />
        <path d="M150 70 C202 70 218 104 215 140 C212 178 190 208 150 208 C110 208 88 178 85 140 C82 104 98 70 150 70Z" :fill="look.skin" stroke-width="4.5" />
        <path d="M150 74 C204 74 218 108 216 140 C214 182 190 207 156 208 C190 190 196 130 190 100 C184 84 168 76 150 74Z" fill="#000" opacity="0.1" stroke="none" />
        <g stroke="none" fill="#ff6f7a" opacity="0.3"><ellipse cx="102" cy="170" rx="12" ry="8" /><ellipse cx="198" cy="170" rx="12" ry="8" /></g>
        <g v-if="who === 'rookie'" stroke="none" fill="#b9714a" opacity="0.6"><circle cx="106" cy="160" r="2" /><circle cx="114" cy="165" r="2" /><circle cx="122" cy="161" r="2" /><circle cx="178" cy="161" r="2" /><circle cx="186" cy="165" r="2" /><circle cx="194" cy="160" r="2" /></g>

        <path v-if="who === 'joker'" d="M150 148 Q172 150 168 168 Q150 176 132 168 Q128 150 150 148Z" fill="#ff5c5c" stroke-width="3.5" />
        <path v-else-if="who === 'professor'" d="M150 142 Q164 170 144 176" fill="none" stroke-width="3.5" />
        <path v-else d="M150 152 Q158 166 147 168" fill="none" stroke-width="3" />

        <!-- eyes -->
        <g v-for="(ex, i) in eyes" :key="i" class="eye" :style="{ transformOrigin: `${ex}px 140px`, animationDelay: delay }">
          <template v-if="face.arcs"><path :d="`M${ex - 15} 146 Q${ex} 122 ${ex + 15} 146`" fill="none" stroke-width="5.5" /></template>
          <template v-else>
            <ellipse :cx="ex" cy="140" rx="15" :ry="mood === 'surprised' ? 21 : 18" fill="#fff" stroke-width="3.5" />
            <circle :cx="ex + face.pupil[0] * 0.6" :cy="141 + face.pupil[1] * 0.6" :r="pupilR" fill="#24151a" stroke="none" />
            <circle :cx="ex + face.pupil[0] * 0.6 + 3" :cy="137 + face.pupil[1] * 0.6" r="2.8" fill="#fff" stroke="none" />
            <g :clip-path="`url(#eye${uid}${i})`"><g class="lid" :style="{ transform: `translateY(${lidShift}px)` }"><rect :x="ex - 17" y="85" width="34" height="36" :fill="look.skin" stroke="none" /><path :d="`M${ex - 17} 121 H${ex + 17}`" stroke-width="3.5" /></g></g>
          </template>
        </g>
        <g v-for="(ex, i) in eyes" :key="'b' + i" class="brow" :style="browStyle(ex, i === 0 ? face.browL : face.browR)">
          <path :d="`M${ex - 17} 111 Q${ex} 105 ${ex + 17} 111`" :stroke="who === 'professor' ? '#8d929a' : look.hair" :stroke-width="look.brow" fill="none" />
        </g>

        <!-- mouth -->
        <g class="mouth" :class="{ talks: face.mouth === 'open' }" :style="{ transformOrigin: `150px ${186 + look.my}px` }" :transform="`translate(0 ${look.my})`">
          <path v-if="face.mouth === 'smile'" d="M128 180 Q150 202 172 180" fill="none" stroke-width="4.5" />
          <template v-else-if="face.mouth === 'grin'"><path d="M122 176 Q150 216 178 176 Q150 188 122 176Z" fill="#5b1620" stroke-width="4" /><path d="M128 179 Q150 191 172 179 L168 186 Q150 197 132 186Z" fill="#fff" stroke="none" /></template>
          <template v-else-if="face.mouth === 'laugh'"><path d="M116 172 Q150 228 184 172 Q150 184 116 172Z" fill="#5b1620" stroke-width="4" /><ellipse cx="150" cy="196" rx="14" ry="7" fill="#e0646f" stroke="none" /></template>
          <template v-else-if="face.mouth === 'open'"><ellipse cx="150" cy="188" rx="17" ry="14" fill="#5b1620" stroke-width="4" /><ellipse cx="150" cy="196" rx="10" ry="5" fill="#e0646f" stroke="none" /></template>
          <ellipse v-else-if="face.mouth === 'o'" cx="150" cy="190" rx="9" ry="13" fill="#5b1620" stroke-width="4" />
          <path v-else-if="face.mouth === 'flat'" d="M132 190 L168 190" fill="none" stroke-width="4.5" />
          <path v-else-if="face.mouth === 'frown'" d="M128 197 Q150 178 172 197" fill="none" stroke-width="4.5" />
          <path v-else-if="face.mouth === 'wavy'" d="M128 192 Q138 182 148 192 T170 190" fill="none" stroke-width="4.5" />
          <path v-else d="M130 192 Q152 196 172 180" fill="none" stroke-width="4.5" />
        </g>

        <!-- character details in front of the face -->
        <template v-if="who === 'professor'">
          <g fill="#d9f6ff" fill-opacity="0.28" stroke="#3a2a20" stroke-width="5"><circle cx="121" cy="141" r="23" /><circle cx="179" cy="141" r="23" /></g>
          <path d="M144 138 Q150 133 156 138 M98 136 L86 130 M202 136 L214 130" fill="none" stroke="#3a2a20" stroke-width="4.5" /><path d="M108 128 Q114 124 120 125" stroke="#fff" stroke-width="3" fill="none" stroke-opacity="0.8" />
          <path d="M118 178 Q150 166 182 178 Q166 186 150 182 Q134 186 118 178Z" fill="#c8ccd2" stroke-width="3.5" />
        </template>
        <template v-else-if="who === 'joker'"><circle cx="150" cy="156" r="10" fill="#ff5c5c" stroke-width="3.5" /><path d="M112 164 Q120 156 128 164 M172 164 Q180 156 188 164" fill="none" stroke-width="3" opacity="0.5" /></template>
        <template v-else-if="who === 'rookie'"><path d="M100 128 q4 -7 10 -3 M190 125 q6 -4 10 3" fill="none" stroke-width="2.5" opacity="0.0" /></template>

        <!-- hair in front, hats -->
        <template v-if="who === 'host'"><path d="M88 102 C92 50 150 26 208 58 C176 56 146 70 124 100 C112 92 100 94 88 102Z" :fill="look.hair" stroke-width="4" /><path d="M162 44 C180 32 204 38 212 54" fill="none" stroke="#fff" stroke-opacity="0.25" stroke-width="4" />
          <g transform="translate(228 70)"><path d="M0 0 l5 13 13 5 -13 5 -5 13 -5 -13 -13 -5 13 -5Z" fill="#ffe27a" stroke-width="2.5" /></g></template>
        <template v-else-if="who === 'rookie'">
          <path d="M86 104 C84 62 112 46 150 46 C188 46 216 62 214 104Z" :fill="look.cloth" stroke-width="4.5" /><rect x="76" y="94" width="148" height="16" rx="6" :fill="look.cloth2" stroke-width="4" />
          <circle cx="150" cy="40" r="7" :fill="look.cloth2" stroke-width="3.5" /><path d="M118 62 C130 54 144 54 156 58" fill="none" stroke="#fff" stroke-opacity="0.3" stroke-width="4" />
          <path d="M92 108 Q98 118 98 134 L86 124Z M208 108 Q202 118 202 134 L214 124Z" :fill="look.hair" stroke-width="3.5" />
        </template>
        <template v-else-if="who === 'professor'"><path d="M120 82 Q150 70 180 82 M110 94 Q150 76 190 94" fill="none" stroke="#9aa0aa" stroke-width="2.5" /></template>
        <template v-else>
          <path d="M96 84 C100 52 124 40 150 40 C176 40 200 52 204 84Z" fill="#7cd959" stroke-width="4.5" /><path d="M150 40 L150 84 M122 46 L122 84 M178 46 L178 84" stroke="#3a8a2a" stroke-width="3" fill="none" />
          <path d="M96 84 C110 90 190 90 204 84 L206 94 C190 102 110 102 94 94Z" fill="#e0402f" stroke-width="4" />
          <g class="prop"><rect x="146" y="12" width="8" height="30" rx="3" fill="#ffd84d" stroke-width="3" /><path d="M110 12 Q150 30 190 12 Q150 2 110 12Z" fill="#3de2ff" stroke-width="3.5" /></g>
        </template>
      </g>

      <!-- effects -->
      <g v-if="face.fx === 'sparkle'" class="fx fx-spark" fill="#ffe27a" :stroke="INK" stroke-width="2">
        <path d="M244 90 l4 11 11 4 -11 4 -4 11 -4 -11 -11 -4 11 -4Z" /><path d="M52 120 l3 8 8 3 -8 3 -3 8 -3 -8 -8 -3 8 -3Z" style="animation-delay:.3s" /><path d="M250 170 l3 8 8 3 -8 3 -3 8 -3 -8 -8 -3 8 -3Z" style="animation-delay:.6s" />
      </g>
      <path v-if="face.fx === 'sweat'" class="fx fx-sweat" d="M232 96 Q246 118 232 128 Q218 118 232 96Z" fill="#8bdcff" :stroke="INK" stroke-width="3" />
      <g v-if="face.fx === 'dots'" class="fx fx-dots" :fill="INK"><circle cx="226" cy="56" r="6" /><circle cx="246" cy="44" r="6" style="animation-delay:.25s" /><circle cx="266" cy="32" r="6" style="animation-delay:.5s" /></g>
      <g v-if="face.fx === 'bolt'" class="fx fx-bolt" :stroke="INK" stroke-width="5" stroke-linecap="round" fill="none"><path d="M236 80 L252 66 M242 100 L262 98 M62 80 L46 66 M56 100 L38 98" /></g>
      <g v-if="face.fx === 'q'" class="fx fx-q" font-weight="900" font-family="system-ui,sans-serif" :stroke="INK" stroke-width="3" paint-order="stroke" fill="#fff"><text x="226" y="70" font-size="54">?</text><text x="62" y="92" font-size="34" style="animation-delay:.4s">?</text></g>
      <g v-if="face.fx === 'ha'" class="fx fx-ha" font-weight="900" font-family="system-ui,sans-serif" :stroke="INK" stroke-width="3" paint-order="stroke" fill="#ffd84d"><text x="226" y="74" font-size="34">HA</text><text x="40" y="96" font-size="26" style="animation-delay:.3s">HA</text></g>
    </g>
  </svg>
</template>
<style scoped>
.cast { display: block; width: 100%; height: 100%; overflow: visible; }
.arm, .fore, .brow, .lid, .head, .body { transition: transform 0.38s cubic-bezier(0.3, 1.4, 0.5, 1); }
.brow, .lid { transition-duration: 0.22s; }
.eye { animation: blink 5.2s infinite; }
.mouth.talks { animation: talk 0.34s ease-in-out infinite; }
.prop { transform-origin: 150px 28px; animation: spin 1.2s linear infinite; transform-box: fill-box; }
.m-bob .body { animation: bob 3.4s ease-in-out infinite; }
.m-talk .body { animation: nod 0.7s ease-in-out infinite; }
.m-hop .body { animation: hop 0.62s ease-in-out infinite; }
.m-jump .body { animation: jump 0.5s ease-out 1 both, bob 3s 0.5s ease-in-out infinite; }
.m-bounce .body { animation: hop 0.4s ease-in-out infinite; }
.m-giggle .body { animation: giggle 0.3s ease-in-out infinite; }
.m-sway .body { animation: sway 1.4s ease-in-out infinite; }
.m-tilt .head { transform: rotate(-7deg); } .m-tilt .body { animation: bob 3.4s ease-in-out infinite; }
.m-droop .head { transform: rotate(5deg) translateY(8px); } .m-droop .body { animation: droop 3.6s ease-in-out infinite; }
.m-lean .body { animation: lean 3.2s ease-in-out infinite; }
.fx-spark path { animation: twinkle 1s ease-in-out infinite; transform-box: fill-box; transform-origin: center; }
.fx-sweat { animation: drip 1.6s ease-in infinite; }
.fx-dots circle { animation: dots 1.2s ease-in-out infinite; }
.fx-bolt { animation: twinkle 0.5s ease-in-out infinite alternate; transform-box: fill-box; transform-origin: center; }
.fx-q text, .fx-ha text { animation: wob 0.9s ease-in-out infinite alternate; transform-box: fill-box; transform-origin: center; }
@keyframes bob { 50% { transform: translateY(-4px); } }
@keyframes nod { 50% { transform: translateY(-6px) rotate(1.2deg); } }
@keyframes hop { 50% { transform: translateY(-16px); } }
@keyframes jump { 0% { transform: translateY(0) scale(1); } 40% { transform: translateY(-22px) scale(1.04, 0.97); } 100% { transform: translateY(0) scale(1); } }
@keyframes giggle { 25% { transform: translate(-2px, -3px) rotate(-1.5deg); } 75% { transform: translate(2px, -3px) rotate(1.5deg); } }
@keyframes sway { 50% { transform: rotate(3deg); } 0%, 100% { transform: rotate(-3deg); } }
@keyframes droop { 50% { transform: translateY(5px) scaleY(0.985); } }
@keyframes lean { 50% { transform: rotate(-2.2deg) translateY(-2px); } }
@keyframes blink { 0%, 94%, 100% { transform: scaleY(1); } 97% { transform: scaleY(0.08); } }
@keyframes talk { 50% { transform: scale(1.06, 0.55); } }
@keyframes twinkle { 50% { transform: scale(0.55); opacity: 0.55; } }
@keyframes drip { 0% { transform: translateY(-6px); opacity: 0; } 30% { opacity: 1; } 100% { transform: translateY(14px); opacity: 0; } }
@keyframes dots { 0%, 100% { opacity: 0.2; } 50% { opacity: 1; } }
@keyframes wob { from { transform: rotate(-8deg) scale(0.95); } to { transform: rotate(8deg) scale(1.08); } }
@keyframes spin { to { transform: rotate(360deg); } }
@media (prefers-reduced-motion: reduce) { .cast *, .cast { animation: none !important; transition: none !important; } }
</style>
