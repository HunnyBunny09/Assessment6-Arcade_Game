<script setup lang="ts">
// The wide Fridge Wars stage: a painted set, five animated cartoon characters, and the things you can click.
// It shows the state it is given (scene, moods, real lists from the kitchen service). It decides nothing.
import { CAST, CAST_IDS, type CastId, type Mood } from '~/utils/cast'
import { CHAR_FOOT, CHAR_H, CHAR_W, CHAR_X, SPOTS, STATIONS, STAGE_RATIO, neighbour, type SceneId, type StationId } from '~/utils/kitchenmap'

const props = defineProps<{
  scene: SceneId
  moods: Record<CastId, Mood>
  interactive: boolean
  speaking: StationId | null
  bubble: { at: CastId; who: string; text: string; kind: 'scripted' | 'ai' | 'service' } | null
  spotlight: CastId | null
  busy: boolean
  scanning: boolean
  usable: string[]
  rejected: string[]
  setAside: string[]
  plated: boolean
}>()
const emit = defineEmits<{ interact: [id: StationId] }>()

const cast = computed(() => CAST_IDS.map((id) => {
  const here = id in SPOTS[props.scene]
  const x = (SPOTS[props.scene] as Record<string, number>)[id] ?? CHAR_X[id]
  return { id, here, x, flip: x > 62, mood: props.moods[id] }
}))
const bubbleX = computed(() => (props.bubble ? ((SPOTS[props.scene] as Record<string, number>)[props.bubble.at] ?? CHAR_X[props.bubble.at]) : 50))
const lightX = computed(() => (props.spotlight ? ((SPOTS[props.scene] as Record<string, number>)[props.spotlight] ?? null) : null))
const trays = computed(() => [
  { key: 'ok', label: 'Accepted', items: props.usable, l: 38.75 },
  { key: 'bad', label: 'Rejected, not food', items: props.rejected, l: 58.1 },
  { key: 'aside', label: 'Set aside, allergy', items: props.setAside, l: 77.5 },
])
function onKey(e: KeyboardEvent) {
  if (!props.interactive || (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft')) return
  const cur = (document.activeElement as HTMLElement | null)?.dataset?.station as StationId | undefined
  const next = neighbour(cur ?? STATIONS[0]!.id, e.key === 'ArrowRight' ? 1 : -1)
  ;(e.currentTarget as HTMLElement).querySelector<HTMLElement>(`[data-station="${next}"]`)?.focus()
  e.preventDefault()
}
</script>
<template>
  <div class="stage" :style="{ aspectRatio: STAGE_RATIO }" @keydown="onKey">
    <KitchenBackdrop :scene="scene" layer="back" />

    <div v-for="c in cast" :key="c.id" class="actor" :class="{ gone: !c.here, talk: c.mood === 'talking' }" :style="{ left: `${c.x}%`, bottom: `${CHAR_FOOT}%`, height: `${CHAR_H}%`, transform: `translateX(-50%) scaleX(${c.flip ? -1 : 1})` }">
      <CastCharacter :who="c.id" :mood="c.mood" />
    </div>

    <KitchenBackdrop class="front" :scene="scene" layer="front" :busy="busy" />

    <!-- lights: everything outside the spotlight dims a little -->
    <div class="dim" :class="{ on: lightX !== null }" :style="{ '--sx': `${lightX ?? 50}%` }" />

    <!-- the three inspection trays -->
    <template v-if="scene === 'inspect'">
      <div v-for="t in trays" :key="t.key" class="tray" :class="t.key" :style="{ left: `${t.l}%` }">
        <TransitionGroup tag="ul" name="drop"><li v-for="(i, n) in t.items.slice(0, 8)" :key="i" :style="{ transitionDelay: `${n * 90}ms` }">{{ i }}</li></TransitionGroup>
        <span v-if="t.items.length > 8" class="more">+{{ t.items.length - 8 }}</span>
      </div>
      <p v-for="t in trays" :key="'l' + t.key" class="traylabel" :class="t.key" :style="{ left: `${t.l}%` }">{{ t.label }} <b>{{ scanning ? '…' : t.items.length }}</b></p>
      <div v-if="scanning" class="scan" aria-hidden="true" />
    </template>

    <!-- the judging table: a big screen for the score, and the plated dish -->
    <div v-if="scene === 'judge'" class="display"><slot name="display" /></div>
    <div v-if="scene === 'judge' && plated" class="plated"><DishArt /></div>

    <!-- the open fridge: the pantry shelves live here -->
    <div v-if="scene === 'fridge'" class="fridge"><slot name="fridge" /></div>

    <SpeechBubble v-if="bubble" :key="bubble.text" :who="bubble.who" :text="bubble.text" :kind="bubble.kind" :x="bubbleX" />

    <!-- things you can click -->
    <template v-if="interactive">
      <button v-for="s in STATIONS" :key="s.id" type="button" class="hot" :class="[s.id, { on: speaking === s.id }]" :data-station="s.id"
        :style="{ left: `${s.box.l}%`, top: `${s.box.t}%`, width: `${s.box.w}%`, height: `${s.box.h}%` }" :aria-label="`${s.name}: ${s.verb}`" @click="emit('interact', s.id)">
        <span class="label">{{ s.name }}<small>{{ s.verb }}</small></span>
      </button>
    </template>
    <slot />
  </div>
</template>
<style scoped>
.stage { position: relative; width: 100%; container-type: inline-size; overflow: hidden; border-radius: 1.4cqw; background: #120a08; box-shadow: 0 1.2cqw 3cqw rgba(0, 0, 0, 0.5), inset 0 0 0 0.25cqw #000; isolation: isolate; }
.actor { position: absolute; aspect-ratio: 300 / 440; z-index: 2; transition: left 0.9s cubic-bezier(0.5, 0, 0.2, 1), opacity 0.6s; will-change: left; }
.front { z-index: 3; }
.actor.gone { opacity: 0; pointer-events: none; }
.dim { position: absolute; inset: 0; z-index: 4; pointer-events: none; opacity: 0; transition: opacity 0.6s; background: radial-gradient(ellipse 16% 78% at var(--sx) 62%, transparent 0 55%, rgba(5, 2, 8, 0.52) 100%); }
.dim.on { opacity: 1; }
.tray { position: absolute; top: 71.5%; width: 17.5%; height: 8.8%; z-index: 5; display: flex; align-items: center; gap: 0.4cqw; padding: 0 0.6cqw; pointer-events: none; }
.tray ul { list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 0.3cqw; align-content: center; }
.tray li { font-size: 0.82cqw; font-weight: 800; text-transform: capitalize; padding: 0.15cqw 0.6cqw; border-radius: 99px; background: #fffdf6; color: #231a12; border: 0.15cqw solid #1c0f12; max-width: 7.6cqw; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tray.ok li { background: #dff6b8; } .tray.bad li { background: #ffc9c0; text-decoration: line-through; } .tray.aside li { background: #ffe3a6; }
.more { font-size: 0.85cqw; font-weight: 800; color: #fff; }
.drop-enter-active { transition: transform 0.5s cubic-bezier(0.3, 1.5, 0.5, 1), opacity 0.3s; } .drop-enter-from { opacity: 0; transform: translateY(-4cqw) rotate(-12deg); }
.traylabel { position: absolute; top: 83.5%; width: 17.5%; margin: 0; z-index: 5; text-align: center; font-size: 1.1cqw; font-weight: 800; letter-spacing: 0.06em; text-transform: uppercase; color: #fff; text-shadow: 0 0.15cqw 0 rgba(0, 0, 0, 0.6); pointer-events: none; }
.traylabel b { font-size: 1.4cqw; margin-left: 0.4cqw; } .traylabel.ok { color: #dff6b8; } .traylabel.bad { color: #ffc9c0; } .traylabel.aside { color: #ffe3a6; }
.scan { position: absolute; left: 33.7%; top: 68%; width: 5%; height: 14%; z-index: 5; pointer-events: none; background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.55), transparent); animation: sweep 2.4s ease-in-out infinite alternate; }
.display { position: absolute; left: 28%; top: 14%; width: 38%; height: 40%; z-index: 5; display: grid; place-items: center; }
.plated { position: absolute; left: 66%; bottom: 20.5%; width: 11%; z-index: 3; transform: translateX(-50%); animation: plate 0.7s cubic-bezier(0.3, 1.5, 0.5, 1); }
.fridge { position: absolute; left: 2.6%; top: 7.5%; width: 60.2%; height: 84%; z-index: 5; }
.hot { position: absolute; z-index: 6; background: transparent; border: 0; border-radius: 1.2cqw; cursor: pointer; padding: 0; font: inherit; color: inherit; }
.hot:hover, .hot:focus-visible, .hot.on { outline: 0.28cqw solid rgba(255, 226, 122, 0.95); outline-offset: -0.1cqw; background: rgba(255, 226, 122, 0.1); }
.hot.fridge { animation: nudge 1.8s ease-in-out infinite; }
.label { position: absolute; left: 50%; bottom: 100%; transform: translate(-50%, 0.4cqw); display: grid; gap: 0.1cqw; text-align: center; white-space: nowrap; background: #fffdf6; color: #231a12; font-size: 1cqw; font-weight: 800; padding: 0.35cqw 0.9cqw; border-radius: 99px; border: 0.2cqw solid #1c0f12; opacity: 0; pointer-events: none; transition: opacity 0.15s; }
.hot.board .label, .hot.fridge .label { bottom: auto; top: 100%; transform: translate(-50%, -0.4cqw); }
.hot.fridge .label { left: 0; transform: none; top: auto; bottom: 4%; left: 8%; }
.label small { font-weight: 600; font-size: 0.8cqw; color: #6a5a48; }
.hot:hover .label, .hot:focus-visible .label { opacity: 1; }
@keyframes sweep { from { transform: translateX(0); } to { transform: translateX(560%); } }
@keyframes plate { from { opacity: 0; transform: translate(-50%, -6cqw) scale(0.7); } to { opacity: 1; transform: translate(-50%, 0) scale(1); } }
@keyframes nudge { 50% { background: rgba(255, 226, 122, 0.16); } }
@media (prefers-reduced-motion: reduce) { .actor, .dim { transition: none; } .scan, .dish, .hot.fridge { animation: none; } }
</style>
