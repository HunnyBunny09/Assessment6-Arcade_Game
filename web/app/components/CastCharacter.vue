<script setup lang="ts">
// One member of the Fridge Wars cast, drawn as a layered 2D cartoon (plain SVG, no outside images).
// Every character shares one template (big head, thick outline, two-tone shading, same proportions); the hair, outfit,
// props and face habits make them different. The mood only changes how the SVG moves: it never changes a result.
import { CAST, faceFor, type CastId, type Mood } from '~/utils/cast'

const props = defineProps<{ who: CastId; mood: Mood }>()
const uid = useId()
const face = computed(() => faceFor(props.who, props.mood))
const info = computed(() => CAST[props.who])

interface Look { skin: string; skin2: string; hair: string; cloth: string; cloth2: string; pants: string; shoes: string; w: number; my: number; brow: number }
const LOOKS: Record<CastId, Look> = {
  host: { skin: '#9b6a4a', skin2: '#7c4f35', hair: '#2a1a14', cloth: '#f2b632', cloth2: '#c68a10', pants: '#2a2038', shoes: '#15101a', w: 1, my: 0, brow: 7 },
  inspector: { skin: '#ecc9a5', skin2: '#cfa57e', hair: '#5b4636', cloth: '#1fa59a', cloth2: '#11726a', pants: '#26343f', shoes: '#14181c', w: 0.82, my: 0, brow: 6 },
  chef: { skin: '#dc9c6e', skin2: '#b97a50', hair: '#2b1a12', cloth: '#fbf6ee', cloth2: '#d6ccbc', pants: '#3a3a46', shoes: '#f2552c', w: 1.12, my: 8, brow: 10 },
  nutritionist: { skin: '#c68a5e', skin2: '#a26b44', hair: '#3b2417', cloth: '#5cb83a', cloth2: '#3c8523', pants: '#2c3e50', shoes: '#f4f7f1', w: 0.9, my: 0, brow: 6 },
  critic: { skin: '#efbd9c', skin2: '#d29a79', hair: '#cfd3d8', cloth: '#8c1d3a', cloth2: '#5a1024', pants: '#1d1417', shoes: '#0d0a0b', w: 1.18, my: 0, brow: 11 },
}
const look = computed(() => LOOKS[props.who])
const INK = '#1c0f12'
const sx = computed(() => ({ L: 150 - 66 * look.value.w, R: 150 + 66 * look.value.w }))

const POSES = {
  rest: { L: [8, 4], R: [-8, -4] }, up: { L: [8, 4], R: [-100, -80] }, both: { L: [100, 80], R: [-100, -80] },
  point: { L: [8, 4], R: [-95, -5] }, cross: { L: [-20, -70], R: [20, 70] }, chin: { L: [8, 4], R: [-55, -130] },
} as const
const pose = computed(() => (face.value.arm === 'up' && ['hop', 'bounce', 'jump'].includes(face.value.motion) ? POSES.both : POSES[face.value.arm]))
const arms = computed(() => (['L', 'R'] as const).map((k) => ({ k, x: sx.value[k], a1: pose.value[k][0], a2: pose.value[k][1] })))

const eyes = [121, 179]
const lidShift = computed(() => 36 * face.value.lid)
const pupilR = computed(() => (props.mood === 'surprised' ? 5.5 : props.mood === 'excited' ? 9 : 8))
const browStyle = (ex: number, b: readonly number[]) => ({ transform: `translateY(${b[0]}px) rotate(${b[1]}deg)`, transformOrigin: `${ex}px 111px` })
const delay = computed(() => `${-(props.who.length * 1.37) % 5}s`)
</script>
<template>
  <svg viewBox="0 0 300 440" class="cast" :class="[`m-${face.motion}`, `who-${who}`]" role="img" :aria-label="`${info.name}, ${mood}`" overflow="visible">
    <defs>
      <clipPath v-for="(ex, i) in eyes" :id="`eye${uid}${i}`"><ellipse :cx="ex" cy="140" rx="15" :ry="mood === 'surprised' ? 21 : 18" /></clipPath>
    </defs>
    <ellipse cx="150" cy="432" rx="84" ry="9" fill="#000" opacity="0.28" />
    <g class="body" :style="{ transformOrigin: '150px 430px' }">
      <!-- legs and shoes -->
      <g :stroke="INK" stroke-width="4" stroke-linejoin="round">
        <rect x="113" y="338" width="34" height="76" rx="13" :fill="look.pants" /><rect x="153" y="338" width="34" height="76" rx="13" :fill="look.pants" />
        <ellipse cx="126" cy="418" rx="24" ry="11" :fill="look.shoes" /><ellipse cx="174" cy="418" rx="24" ry="11" :fill="look.shoes" />
      </g>
      <path v-if="who === 'critic'" d="M108 414 Q124 408 140 414 M160 414 Q176 408 192 414" stroke="#fff" stroke-opacity="0.35" stroke-width="3" fill="none" stroke-linecap="round" />

      <!-- torso and outfit -->
      <g :transform="`translate(150 0) scale(${look.w} 1) translate(-150 0)`" :stroke="INK" stroke-width="4" stroke-linejoin="round" stroke-linecap="round">
        <rect x="132" y="196" width="36" height="46" :fill="look.skin2" />
        <path d="M82 236 Q150 212 218 236 Q234 292 228 350 Q150 366 72 350 Q66 292 82 236Z" :fill="look.cloth" />
        <path d="M150 238 Q198 232 218 236 Q234 292 228 350 Q190 358 170 358 Q196 300 150 238Z" fill="#000" opacity="0.14" stroke="none" />
        <template v-if="who === 'host'">
          <path d="M150 238 L120 236 L136 296 L150 270Z M150 238 L180 236 L164 296 L150 270Z" fill="#fff6d0" />
          <path d="M150 270 L136 296 L150 350 L164 296Z" fill="#fff" stroke="none" />
          <path d="M120 236 L96 262 L126 300 L136 296Z M180 236 L204 262 L174 300 L164 296Z" :fill="look.cloth2" />
          <path d="M132 246 L168 246 L158 262 L142 262Z" fill="#e0402f" /><circle cx="150" cy="254" r="5" fill="#b92c1e" />
          <g stroke="none" fill="#fff6d0" opacity="0.8"><circle cx="100" cy="300" r="3" /><circle cx="116" cy="326" r="3" /><circle cx="196" cy="310" r="3" /><circle cx="210" cy="288" r="3" /></g>
        </template>
        <template v-else-if="who === 'inspector'">
          <path d="M150 236 L128 236 L138 262 L150 250Z M150 236 L172 236 L162 262 L150 250Z" fill="#e8fffb" />
          <path d="M150 250 L142 262 L150 330 L158 262Z" fill="#17323a" />
          <rect x="164" y="282" width="30" height="26" rx="4" :fill="look.cloth2" /><path d="M164 290 H194" stroke-width="3" />
          <path d="M104 282 l6 12 13 2 -10 9 3 13 -12 -7 -12 7 3 -13 -10 -9 13 -2Z" fill="#ffd34d" transform="translate(-2 -6) scale(0.82)" />
          <path d="M80 332 H220" stroke="#0c2a27" stroke-width="9" /><rect x="140" y="326" width="20" height="12" rx="2" fill="#d6b24a" stroke-width="3" />
        </template>
        <template v-else-if="who === 'chef'">
          <path d="M150 238 L150 354" stroke-width="3" /><path d="M118 238 L150 262 L182 238 L172 270 L150 282 L128 270Z" fill="#f2552c" />
          <g fill="#f2552c" stroke-width="3"><circle cx="128" cy="296" r="6" /><circle cx="172" cy="296" r="6" /><circle cx="130" cy="322" r="6" /><circle cx="170" cy="322" r="6" /></g>
          <path d="M92 306 Q150 292 208 306 L220 354 Q150 368 80 354Z" fill="#f2552c" /><path d="M100 318 H200" stroke="#a62f12" stroke-width="3" />
          <rect x="128" y="326" width="44" height="26" rx="6" fill="#c9401c" stroke-width="3" />
        </template>
        <template v-else-if="who === 'nutritionist'">
          <path d="M120 238 Q150 270 180 238 L176 300 L124 300Z" fill="#5cb83a" stroke-width="3" />
          <path d="M82 236 L124 238 L132 352 L72 350 Q66 292 82 236Z M218 236 L176 238 L168 352 L228 350 Q234 292 218 236Z" fill="#f7faf2" />
          <path d="M124 238 L110 262 L132 270Z M176 238 L190 262 L168 270Z" fill="#fff" />
          <path d="M140 240 Q132 270 146 290 M160 240 Q168 270 154 290" fill="none" stroke="#2f7a1e" stroke-width="3" />
          <rect x="140" y="288" width="22" height="30" rx="4" fill="#fff" stroke-width="3" /><path d="M146 298 h10 M146 306 h10" stroke-width="2.5" /><path d="M96 292 h18" stroke-width="3" stroke="#3c8523" />
        </template>
        <template v-else>
          <path d="M122 236 L150 270 L178 236 L168 232 L150 252 L132 232Z" fill="#fff" stroke-width="3" />
          <path d="M150 262 L136 354 M150 262 L164 354" stroke-width="3" fill="none" /><path d="M138 244 L162 244 L150 276Z" fill="#14090c" stroke-width="3" />
          <g fill="#e3b341" stroke-width="3"><circle cx="128" cy="290" r="6" /><circle cx="172" cy="290" r="6" /><circle cx="130" cy="322" r="6" /><circle cx="170" cy="322" r="6" /></g>
          <path d="M80 242 H118 L112 252 H84Z M182 242 H220 L216 252 H188Z" fill="#e3b341" stroke-width="3" />
        </template>
      </g>

      <!-- arms: an upper arm and a forearm that bend, so every pose moves -->
      <g v-for="a in arms" :key="a.k" class="arm" :style="{ transform: `rotate(${a.a1}deg)`, transformOrigin: `${a.x}px 248px` }">
        <line :x1="a.x" y1="248" :x2="a.x" y2="302" :stroke="INK" stroke-width="31" stroke-linecap="round" />
        <line :x1="a.x" y1="248" :x2="a.x" y2="302" :stroke="who === 'nutritionist' ? '#f7faf2' : look.cloth" stroke-width="23" stroke-linecap="round" />
        <g class="fore" :style="{ transform: `rotate(${a.a2}deg)`, transformOrigin: `${a.x}px 302px` }">
          <!-- props sit behind the hand -->
          <template v-if="a.k === 'R' && who === 'inspector'"><g><rect :x="a.x - 3" y="352" width="6" height="42" rx="3" fill="#6a4a2a" :stroke="INK" stroke-width="3" /><circle :cx="a.x" cy="412" r="22" fill="#bfeee9" fill-opacity="0.65" :stroke="INK" stroke-width="5" /><circle :cx="a.x" cy="412" r="18" fill="none" stroke="#8a8f94" stroke-width="3" /><path :d="`M${a.x - 11} 404 Q${a.x - 6} 397 ${a.x} 397`" stroke="#fff" stroke-width="3" fill="none" stroke-linecap="round" /></g></template>
          <template v-else-if="a.k === 'R' && who === 'chef'"><g><rect :x="a.x - 4" y="350" width="8" height="52" rx="4" fill="#b8793e" :stroke="INK" stroke-width="3" /><ellipse :cx="a.x" cy="414" rx="14" ry="19" fill="#d9964f" :stroke="INK" stroke-width="3" /></g></template>
          <template v-else-if="a.k === 'R' && who === 'host'"><g><rect :x="a.x - 4" y="352" width="8" height="30" rx="4" fill="#2b2b33" :stroke="INK" stroke-width="3" /><circle :cx="a.x" cy="394" r="13" fill="#9aa0aa" :stroke="INK" stroke-width="3" /><path :d="`M${a.x - 9} 388 H${a.x + 9} M${a.x - 10} 394 H${a.x + 10} M${a.x - 9} 400 H${a.x + 9}`" stroke="#555a63" stroke-width="2" /></g></template>
          <template v-else-if="a.k === 'R' && who === 'critic'"><g><rect :x="a.x - 3" y="352" width="6" height="30" rx="3" fill="#c9ced6" :stroke="INK" stroke-width="3" /><ellipse :cx="a.x" cy="394" rx="11" ry="14" fill="#e6eaf0" :stroke="INK" stroke-width="3" /></g></template>
          <template v-else-if="a.k === 'L' && who === 'inspector'"><g><rect :x="a.x - 24" y="350" width="48" height="62" rx="5" fill="#e9dfcb" :stroke="INK" stroke-width="3.5" /><rect :x="a.x - 12" y="344" width="24" height="12" rx="3" fill="#8e7b5e" :stroke="INK" stroke-width="3" /><path :d="`M${a.x - 15} 372 h30 M${a.x - 15} 382 h30 M${a.x - 15} 392 h20`" stroke="#7a6a52" stroke-width="2.5" /><path :d="`M${a.x - 15} 402 l4 4 8 -9`" stroke="#2fa84f" stroke-width="3" fill="none" stroke-linecap="round" /></g></template>
          <template v-else-if="a.k === 'L' && who === 'nutritionist'"><g><rect :x="a.x - 24" y="352" width="48" height="64" rx="7" fill="#2c3a2c" :stroke="INK" stroke-width="3.5" /><rect :x="a.x - 19" y="358" width="38" height="50" rx="3" fill="#d9f6c9" /><rect :x="a.x - 14" y="388" width="7" height="14" fill="#5cb83a" /><rect :x="a.x - 4" y="378" width="7" height="24" fill="#f2b632" /><rect :x="a.x + 6" y="368" width="7" height="34" fill="#f2552c" /><circle :cx="a.x - 8" cy="368" r="4" fill="#3c8523" /></g></template>
          <line :x1="a.x" y1="302" :x2="a.x" y2="346" :stroke="INK" stroke-width="29" stroke-linecap="round" />
          <line :x1="a.x" y1="302" :x2="a.x" y2="346" :stroke="who === 'nutritionist' ? '#f7faf2' : look.cloth" stroke-width="21" stroke-linecap="round" />
          <rect :x="a.x - 14" y="334" width="28" height="9" rx="4" :fill="who === 'chef' ? '#fff' : look.cloth2" :stroke="INK" stroke-width="3" />
          <circle :cx="a.x" cy="356" r="13" :fill="look.skin" :stroke="INK" stroke-width="3.5" />
          <path v-if="face.arm === 'point' && a.k === 'R'" :d="`M${a.x} 366 L${a.x} 392`" :stroke="INK" stroke-width="12" stroke-linecap="round" />
          <path v-if="face.arm === 'point' && a.k === 'R'" :d="`M${a.x} 366 L${a.x} 392`" :stroke="look.skin" stroke-width="6" stroke-linecap="round" />
        </g>
        <circle :cx="a.x" cy="248" r="15" :fill="who === 'nutritionist' ? '#f7faf2' : look.cloth" :stroke="INK" stroke-width="3.5" />
      </g>

      <!-- head -->
      <g class="head" :style="{ transformOrigin: '150px 200px' }" :stroke="INK" stroke-linejoin="round" stroke-linecap="round">
        <!-- hair behind the face -->
        <template v-if="who === 'host'"><path d="M80 130 C66 60 118 30 172 40 C222 50 240 96 220 132 C206 96 180 84 150 86 C120 86 96 98 80 130Z" :fill="look.hair" stroke-width="4" /></template>
        <template v-else-if="who === 'nutritionist'"><circle cx="150" cy="38" r="27" :fill="look.hair" stroke-width="4" /><path d="M84 150 C66 90 100 56 150 56 C200 56 234 90 216 150Z" :fill="look.hair" stroke-width="4" /></template>
        <template v-else-if="who === 'critic'"><path d="M82 124 C78 70 118 52 156 54 C198 56 224 80 218 124Z" :fill="look.hair" stroke-width="4" /></template>
        <template v-else-if="who === 'chef'"><circle cx="86" cy="116" r="14" :fill="look.hair" stroke-width="3.5" /><circle cx="214" cy="116" r="14" :fill="look.hair" stroke-width="3.5" /></template>

        <circle cx="86" cy="146" r="13" :fill="look.skin" stroke-width="3.5" /><circle cx="214" cy="146" r="13" :fill="look.skin" stroke-width="3.5" />
        <path v-if="who === 'chef'" d="M150 72 C206 72 224 108 222 144 C220 184 192 208 150 208 C108 208 80 184 78 144 C76 108 94 72 150 72Z" :fill="look.skin" stroke-width="4.5" />
        <path v-else-if="who === 'critic'" d="M150 70 C204 70 218 106 216 140 C216 190 198 208 150 208 C102 208 84 190 84 140 C82 106 96 70 150 70Z" :fill="look.skin" stroke-width="4.5" />
        <path v-else d="M150 70 C202 70 218 104 215 140 C212 178 190 208 150 208 C110 208 88 178 85 140 C82 104 98 70 150 70Z" :fill="look.skin" stroke-width="4.5" />
        <path d="M150 74 C204 74 218 108 216 140 C214 182 190 207 156 208 C190 190 196 130 190 100 C184 84 168 76 150 74Z" fill="#000" opacity="0.1" stroke="none" />
        <g stroke="none" fill="#ff6f7a" :opacity="who === 'critic' ? 0.16 : 0.3"><ellipse cx="102" cy="170" rx="12" ry="8" /><ellipse cx="198" cy="170" rx="12" ry="8" /></g>

        <!-- nose -->
        <circle v-if="who === 'chef'" cx="150" cy="162" r="12" fill="#e58a62" stroke-width="3.5" />
        <path v-else-if="who === 'inspector'" d="M150 142 Q164 170 146 176" fill="none" stroke-width="3.5" />
        <path v-else-if="who === 'critic'" d="M146 140 Q166 168 142 176 Q150 178 160 174" fill="none" stroke-width="3.5" />
        <path v-else d="M150 152 Q158 166 147 168" fill="none" stroke-width="3" />

        <!-- eyes -->
        <g v-for="(ex, i) in eyes" :key="i" class="eye" :style="{ transformOrigin: `${ex}px 140px`, animationDelay: delay }">
          <template v-if="face.arcs"><path :d="`M${ex - 15} 146 Q${ex} 122 ${ex + 15} 146`" fill="none" stroke-width="5.5" /></template>
          <template v-else>
            <ellipse :cx="ex" cy="140" rx="15" :ry="mood === 'surprised' ? 21 : 18" fill="#fff" stroke-width="3.5" />
            <circle :cx="ex + face.pupil[0] * 0.6" :cy="141 + face.pupil[1] * 0.6" :r="pupilR" fill="#24151a" stroke="none" />
            <circle :cx="ex + face.pupil[0] * 0.6 + 3" :cy="137 + face.pupil[1] * 0.6" r="2.8" fill="#fff" stroke="none" />
            <circle v-if="mood === 'excited'" :cx="ex + face.pupil[0] * 0.6 - 3" :cy="145 + face.pupil[1] * 0.6" r="1.8" fill="#fff" stroke="none" />
            <g :clip-path="`url(#eye${uid}${i})`"><g class="lid" :style="{ transform: `translateY(${lidShift}px)` }"><rect :x="ex - 17" y="85" width="34" height="36" :fill="look.skin" stroke="none" /><path :d="`M${ex - 17} 121 H${ex + 17}`" stroke-width="3.5" /></g></g>
          </template>
        </g>
        <g v-for="(ex, i) in eyes" :key="'b' + i" class="brow" :style="browStyle(ex, i === 0 ? face.browL : face.browR)">
          <path :d="`M${ex - 17} 111 Q${ex} ${i === 0 ? 105 : 105} ${ex + 17} 111`" :stroke="who === 'critic' ? '#6e7480' : look.hair" :stroke-width="look.brow" fill="none" />
        </g>
        <g v-if="who === 'inspector'" fill="none" stroke-width="2.5" opacity="0.4"><path d="M106 160 Q121 165 136 160 M164 160 Q179 165 194 160" /></g>
        <g v-if="who === 'critic'" fill="none" stroke-width="2.5" opacity="0.35"><path d="M112 98 Q150 90 188 98 M118 88 Q150 82 182 88 M120 162 Q114 184 126 198 M180 162 Q186 184 174 198" /></g>
        <g v-if="who === 'nutritionist'" stroke="none" fill="#7a4b2a" opacity="0.5"><circle cx="136" cy="164" r="1.8" /><circle cx="144" cy="168" r="1.8" /><circle cx="164" cy="166" r="1.8" /><circle cx="157" cy="171" r="1.8" /></g>

        <!-- mouth -->
        <g class="mouth" :class="{ talks: face.mouth === 'open' }" :style="{ transformOrigin: `150px ${186 + look.my}px` }" :transform="`translate(0 ${look.my})`">
          <path v-if="face.mouth === 'smile'" d="M128 180 Q150 202 172 180" fill="none" stroke-width="4.5" />
          <template v-else-if="face.mouth === 'grin'"><path d="M122 176 Q150 216 178 176 Q150 188 122 176Z" fill="#5b1620" stroke-width="4" /><path d="M128 179 Q150 191 172 179 L168 186 Q150 197 132 186Z" fill="#fff" stroke="none" /></template>
          <template v-else-if="face.mouth === 'open'"><ellipse cx="150" cy="188" rx="17" ry="14" fill="#5b1620" stroke-width="4" /><ellipse cx="150" cy="196" rx="10" ry="5" fill="#e0646f" stroke="none" /></template>
          <ellipse v-else-if="face.mouth === 'o'" cx="150" cy="190" rx="9" ry="13" fill="#5b1620" stroke-width="4" />
          <path v-else-if="face.mouth === 'flat'" d="M132 190 L168 190" fill="none" stroke-width="4.5" />
          <path v-else-if="face.mouth === 'frown'" d="M128 197 Q150 178 172 197" fill="none" stroke-width="4.5" />
          <path v-else d="M130 192 Q152 196 172 180" fill="none" stroke-width="4.5" />
        </g>

        <!-- character details in front of the face -->
        <template v-if="who === 'chef'"><path d="M114 178 C122 160 148 170 150 178 C152 170 178 160 186 178 C192 190 170 190 150 184 C130 190 108 190 114 178Z" fill="#2b1a12" stroke-width="3.5" /><path d="M112 176 Q100 168 104 158 M188 176 Q200 168 196 158" fill="none" stroke-width="4" /></template>
        <template v-else-if="who === 'inspector'"><path d="M128 178 Q150 170 172 178 Q150 176 128 178Z" fill="#3a2a20" stroke-width="3.5" /></template>
        <template v-else-if="who === 'critic'"><path d="M136 198 Q150 226 164 198 Q150 206 136 198Z" fill="#aeb3bb" stroke-width="3" /><path d="M126 184 Q150 176 174 184" fill="none" stroke="#aeb3bb" stroke-width="4" /></template>
        <template v-else-if="who === 'nutritionist'"><g fill="#cdeec0" fill-opacity="0.25" stroke="#2f7a1e" stroke-width="5"><circle cx="121" cy="141" r="23" /><circle cx="179" cy="141" r="23" /></g><path d="M144 138 Q150 133 156 138 M98 136 L86 130 M202 136 L214 130" fill="none" stroke="#2f7a1e" stroke-width="4.5" /><path d="M108 128 Q114 124 120 125" stroke="#fff" stroke-width="3" fill="none" stroke-opacity="0.8" /></template>
        <template v-else><path d="M214 146 Q220 200 172 202" fill="none" stroke="#2b2b33" stroke-width="4" /><circle cx="170" cy="202" r="7" fill="#2b2b33" stroke-width="3" /></template>

        <!-- hair in front, hats -->
        <template v-if="who === 'host'"><path d="M92 100 C96 54 152 36 204 64 C176 62 146 72 124 100 C112 92 102 94 92 100Z" :fill="look.hair" stroke-width="4" /><path d="M160 50 C176 38 198 42 206 56" fill="none" stroke="#fff" stroke-opacity="0.25" stroke-width="4" /></template>
        <template v-else-if="who === 'nutritionist'">
          <path d="M98 100 C122 122 150 116 176 88 C158 104 130 102 98 100Z M196 104 C200 90 190 78 176 80 C190 90 190 98 196 104Z" :fill="look.hair" stroke-width="3.5" />
          <rect x="138" y="2" width="8" height="62" rx="3" fill="#f2b632" stroke-width="3.5" transform="rotate(34 150 40)" /><path d="M128 62 L130 56 L136 60Z" fill="#f0c9a4" stroke-width="2" transform="rotate(34 150 40) translate(14 -8)" />
        </template>
        <template v-else-if="who === 'critic'"><path d="M84 112 C86 80 116 66 150 70 C138 74 124 86 120 108 C108 90 96 92 84 112Z M216 112 C214 80 184 66 150 70 C168 76 182 88 182 108 C194 90 206 92 216 112Z" :fill="look.hair" stroke-width="3.5" /><path d="M120 80 Q150 70 180 80 M110 92 Q150 78 190 92" fill="none" stroke="#9aa0aa" stroke-width="2.5" /></template>
        <template v-else-if="who === 'inspector'">
          <path d="M86 102 C82 60 112 40 150 40 C188 40 218 60 214 102Z" :fill="look.cloth" stroke-width="4.5" />
          <rect x="80" y="86" width="140" height="18" rx="7" :fill="look.cloth2" stroke-width="4.5" />
          <path d="M96 104 Q150 124 204 104 Q204 98 150 100 Q96 98 96 104Z" fill="#0c2a27" stroke-width="3.5" />
          <path d="M150 52 l6 12 13 2 -10 9 3 13 -12 -7 -12 7 3 -13 -10 -9 13 -2Z" fill="#ffd34d" stroke-width="3" transform="translate(0 -3) scale(0.82) translate(33 8)" />
          <path d="M94 114 L100 112 L102 144 L94 136Z M206 114 L200 112 L198 144 L206 136Z" :fill="look.hair" stroke-width="3" />
        </template>
        <template v-else>
          <g><circle cx="108" cy="58" r="26" fill="#fffdf8" stroke-width="4.5" /><circle cx="192" cy="58" r="26" fill="#fffdf8" stroke-width="4.5" /><circle cx="150" cy="36" r="32" fill="#fffdf8" stroke-width="4.5" /><circle cx="128" cy="62" r="24" fill="#fffdf8" stroke="none" /><circle cx="172" cy="62" r="24" fill="#fffdf8" stroke="none" /></g>
          <rect x="94" y="72" width="112" height="30" rx="8" fill="#fffdf8" stroke-width="4.5" /><path d="M118 74 V100 M138 74 V100 M162 74 V100 M182 74 V100" stroke="#d6ccbc" stroke-width="3" /><rect x="94" y="94" width="112" height="8" fill="#f2552c" stroke-width="3.5" />
          <path d="M130 30 Q124 50 130 62 M170 30 Q176 50 170 62" fill="none" stroke="#d6ccbc" stroke-width="3" />
        </template>
      </g>

      <!-- effects -->
      <g v-if="face.fx === 'sparkle'" class="fx fx-spark" fill="#ffe27a" :stroke="INK" stroke-width="2">
        <path d="M244 90 l4 11 11 4 -11 4 -4 11 -4 -11 -11 -4 11 -4Z" /><path d="M52 120 l3 8 8 3 -8 3 -3 8 -3 -8 -8 -3 8 -3Z" style="animation-delay:.3s" /><path d="M250 170 l3 8 8 3 -8 3 -3 8 -3 -8 -8 -3 8 -3Z" style="animation-delay:.6s" />
      </g>
      <path v-if="face.fx === 'sweat'" class="fx fx-sweat" d="M232 96 Q246 118 232 128 Q218 118 232 96Z" fill="#8bdcff" :stroke="INK" stroke-width="3" />
      <g v-if="face.fx === 'dots'" class="fx fx-dots" :fill="INK"><circle cx="226" cy="56" r="6" /><circle cx="246" cy="44" r="6" style="animation-delay:.25s" /><circle cx="266" cy="32" r="6" style="animation-delay:.5s" /></g>
      <g v-if="face.fx === 'bolt'" class="fx fx-bolt" :stroke="INK" stroke-width="5" stroke-linecap="round" fill="none"><path d="M236 80 L252 66 M242 100 L262 98 M62 80 L46 66 M56 100 L38 98" /></g>
    </g>
  </svg>
</template>
<style scoped>
.cast { display: block; width: 100%; height: 100%; overflow: visible; }
.arm, .fore, .brow, .lid, .head, .body { transition: transform 0.38s cubic-bezier(0.3, 1.4, 0.5, 1); }
.brow, .lid { transition-duration: 0.22s; }
.eye { animation: blink 5.2s infinite; }
.mouth.talks { animation: talk 0.34s ease-in-out infinite; }
.m-bob .body { animation: bob 3.4s ease-in-out infinite; }
.m-talk .body { animation: nod 0.7s ease-in-out infinite; }
.m-hop .body { animation: hop 0.62s ease-in-out infinite; }
.m-jump .body { animation: jump 0.5s ease-out 1 both, bob 3s 0.5s ease-in-out infinite; }
.m-bounce .body { animation: hop 0.4s ease-in-out infinite; }
.m-tilt .head { transform: rotate(-7deg); } .m-tilt .body { animation: bob 3.4s ease-in-out infinite; }
.m-droop .head { transform: rotate(5deg) translateY(8px); } .m-droop .body { animation: droop 3.6s ease-in-out infinite; }
.m-lean .body { animation: lean 3.2s ease-in-out infinite; }
.fx-spark path { animation: twinkle 1s ease-in-out infinite; transform-box: fill-box; transform-origin: center; }
.fx-sweat { animation: drip 1.6s ease-in infinite; }
.fx-dots circle { animation: dots 1.2s ease-in-out infinite; }
.fx-bolt { animation: twinkle 0.5s ease-in-out infinite alternate; transform-box: fill-box; transform-origin: center; }
@keyframes bob { 50% { transform: translateY(-4px); } }
@keyframes nod { 50% { transform: translateY(-6px) rotate(1.2deg); } }
@keyframes hop { 50% { transform: translateY(-16px); } }
@keyframes jump { 0% { transform: translateY(0) scale(1); } 40% { transform: translateY(-22px) scale(1.04, 0.97); } 100% { transform: translateY(0) scale(1); } }
@keyframes droop { 50% { transform: translateY(5px) scaleY(0.985); } }
@keyframes lean { 50% { transform: rotate(-2.2deg) translateY(-2px); } }
@keyframes blink { 0%, 94%, 100% { transform: scaleY(1); } 97% { transform: scaleY(0.08); } }
@keyframes talk { 50% { transform: scale(1.06, 0.55); } }
@keyframes twinkle { 50% { transform: scale(0.55); opacity: 0.55; } }
@keyframes drip { 0% { transform: translateY(-6px); opacity: 0; } 30% { opacity: 1; } 100% { transform: translateY(14px); opacity: 0; } }
@keyframes dots { 0%, 100% { opacity: 0.2; } 50% { opacity: 1; } }
@media (prefers-reduced-motion: reduce) { .cast *, .cast { animation: none !important; transition: none !important; } }
</style>
