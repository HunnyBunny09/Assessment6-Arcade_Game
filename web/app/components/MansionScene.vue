<script setup lang="ts">
// Blackthorn Manor, explorable. Walk with WASD or the arrow keys, or click the floor. Everything here is visual:
// it can only tell the page what you walked up to or clicked. The game service decides every result.
import { onBeforeUnmount, onMounted, ref, toRef, watch } from 'vue'
import type { Named } from '~/utils/mystery'
import { toScreen } from '~/utils/screen'
import { isTypingTarget } from '~/utils/keys'
import { disposeGlbs } from '~/composables/useGlb'
import { SUSPECT_COLORS } from '~/utils/mystery'
import { FILES_SPOT, LAYOUT, ROOM_HOTSPOTS, SPAWN, SUSPECT_SPOTS, focusPoint, roomCenter, roomIndexAt, nearestTarget, reachOf, standPoint, type Near, type SceneTarget } from '~/utils/mansion'

const props = defineProps<{
  rooms: Named[]; suspects: (Named & { role?: string })[]; searched: string[]
  active: string[]; focus: SceneTarget | null; speaking: string[]; found: string | null
  canInteract: boolean; still: boolean
}>()
const emit = defineEmits<{ near: [target: SceneTarget | null]; interact: [target: SceneTarget] }>()

const FOV = 45
const COLORS = SUSPECT_COLORS
const FLAT = -Math.PI / 2

// ---- which thing is nearest, and the prompt for it
const near = ref<Near | null>(null)
let pending: SceneTarget | null = null

function targetOf(n: Near | null): SceneTarget | null {
  if (!n) return null
  if (n.kind === 'files') return { kind: 'files', id: 'files' }
  const id = n.kind === 'suspect' ? props.suspects[n.index]?.id : props.rooms[n.index]?.id
  return id ? { kind: n.kind, id } : null
}
const sameTarget = (a: SceneTarget | null, b: SceneTarget | null) => !!a && !!b && a.kind === b.kind && a.id === b.id

function indexOf(target: SceneTarget): number {
  if (target.kind === 'suspect') return props.suspects.findIndex((s) => s.id === target.id)
  if (target.kind === 'room') return props.rooms.findIndex((r) => r.id === target.id)
  return 0
}

// ---- the walker: movement, collision, camera
const stage = ref<HTMLElement | null>(null)
const box = ref({ width: 800, height: 500 })
const tags = ref<{ key: string; x: number; y: number; text: string; cls: string }[]>([])
const promptAt = ref<{ x: number; y: number; text: string; sub: string } | null>(null)

const walker = useWalker({
  layout: LAYOUT, spawn: SPAWN, still: toRef(props, 'still'),
  onManual: () => { pending = null },
  lookBias: roomCenter,
  onFrame: () => {
    // nearest target, with a little stickiness so two close things do not flicker
    const now = nearestTarget(walker.player.value)
    const was = near.value
    let chosen = now
    if (was && now && (was.kind !== now.kind || was.index !== now.index)) {
      const old = reachOf(walker.player.value, was.kind, was.index)
      if (old && old.distance < now.distance + 0.25) chosen = old
    }
    near.value = chosen
    const a = targetOf(was); const b = targetOf(near.value)
    if (!sameTarget(a, b)) emit('near', b)

    if (pending) {
      const stand = standPoint(pending.kind, indexOf(pending))
      if (stand && Math.hypot(stand.x - walker.player.value.x, stand.z - walker.player.value.z) < 0.5) {
        const go = pending; pending = null
        emit('interact', go)
      }
    }

    const view = { pos: walker.camPos.value, look: walker.camLook.value, fov: FOV, width: box.value.width, height: box.value.height }
    const out: typeof tags.value = []
    props.suspects.slice(0, 5).forEach((s, i) => {
      const p = SUSPECT_SPOTS[i]!
      const speaking = props.speaking.includes(s.id)
      const at = toScreen(view, p.x, speaking ? 2.15 : 1.85, p.z)
      if (at.visible) out.push({ key: `s-${s.id}`, x: at.x, y: at.y, text: s.name, cls: speaking ? 'name speaking' : 'name' })
      if (speaking && at.visible) {
        const bubble = toScreen(view, p.x, 2.5, p.z)
        out.push({ key: `b-${s.id}`, x: bubble.x, y: bubble.y, text: '💬 …', cls: 'bubble' })
      }
    })
    props.rooms.slice(0, 4).forEach((r, i) => {
      const h = ROOM_HOTSPOTS[i]!
      const at = toScreen(view, h.x, 1.9, h.z)
      if (at.visible) out.push({ key: `r-${r.id}`, x: at.x, y: at.y, text: props.searched.includes(r.id) ? `${r.name} · Clue found ✔` : r.name, cls: props.searched.includes(r.id) ? 'room found' : 'room' })
    })
    const files = toScreen(view, FILES_SPOT.x, 1.6, FILES_SPOT.z)
    if (files.visible) out.push({ key: 'files', x: files.x, y: files.y, text: 'Case files', cls: 'room' })
    tags.value = out

    const target = targetOf(near.value)
    if (target && props.canInteract && near.value) {
      const spot = near.value.kind === 'suspect' ? SUSPECT_SPOTS[near.value.index]! : near.value.kind === 'room' ? ROOM_HOTSPOTS[near.value.index]! : FILES_SPOT
      const at = toScreen(view, spot.x, near.value.kind === 'suspect' ? 2.5 : 2.3, spot.z)
      promptAt.value = at.visible ? { x: at.x, y: at.y, text: promptText(target), sub: promptSub(target) } : null
    } else promptAt.value = null
  },
})

function promptSub(target: SceneTarget): string {
  return target.kind === 'suspect' ? (props.suspects.find((x) => x.id === target.id)?.role ?? '') : ''
}
function promptText(target: SceneTarget): string {
  if (target.kind === 'suspect') return `Press E or click to question ${props.suspects.find((s) => s.id === target.id)?.name ?? 'them'}`
  if (target.kind === 'files') return 'Press E or click to open the case files'
  const room = props.rooms.find((r) => r.id === target.id)
  return props.searched.includes(target.id) ? `${room?.name ?? 'This room'} already searched` : `Press E or click to search ${room?.name ?? 'this room'}`
}

// ---- panel -> scene: choosing something in the side panel frames it here
watch(() => props.focus, (target) => {
  if (!target) { walker.frameOn(null); return }
  if (sameTarget(target, targetOf(near.value))) return
  const spot = focusPoint(target.kind, indexOf(target))
  walker.frameOn(spot)
})

// a question was asked: look at who is answering
watch(() => props.speaking.join(','), (ids) => {
  const first = ids.split(',')[0]
  const i = props.suspects.findIndex((x) => x.id === first)
  if (i >= 0) walker.frameOn(focusPoint('suspect', i))
})
// a clue was found: a ring bursts out from the spot
const foundAt = ref(-10)
const foundIndex = ref(-1)
watch(() => props.found, (id) => {
  if (!id) return
  foundIndex.value = props.rooms.findIndex((r) => r.id === id)
  foundAt.value = walker.t.value
})
const burst = computed(() => Math.max(0, walker.t.value - foundAt.value))

// ---- scene -> page
function choose(target: SceneTarget) {
  walker.frameOn(focusPoint(target.kind, indexOf(target)))
  emit('interact', target)
}
function clickSuspect(id: string, e?: { stopPropagation?: () => void }) {
  e?.stopPropagation?.()
  ;(document.activeElement as HTMLElement | null)?.blur?.()
  choose({ kind: 'suspect', id })
}
function clickSpot(target: SceneTarget, e?: { stopPropagation?: () => void }) {
  e?.stopPropagation?.()
  ;(document.activeElement as HTMLElement | null)?.blur?.()
  const here = targetOf(near.value)
  if (sameTarget(here, target)) { choose(target); return }
  const stand = standPoint(target.kind, indexOf(target))
  if (!stand) return
  pending = target
  walker.walkTo(stand.x, stand.z)
}
function clickFloor(e?: { point?: { x: number; z: number } }) {
  if (!e?.point) return
  ;(document.activeElement as HTMLElement | null)?.blur?.()
  pending = null
  walker.walkTo(e.point.x, e.point.z)
}
// the mini-map: click a room or the floor plan to walk there, or a marker to go to it
function mapGo(p: { x: number; z: number }) { clickFloor({ point: p }) }
function mapRoom(i: number) { const h = ROOM_HOTSPOTS[i]; if (h) clickFloor({ point: h.stand }) }
function mapMarker(t: SceneTarget) { if (t.kind === 'suspect') clickSuspect(t.id); else clickSpot(t) }
const roomIndex = computed(() => roomIndexAt(walker.player.value))
const roomName = computed(() => (roomIndex.value >= 0 ? (props.rooms[roomIndex.value]?.name ?? 'Unknown') : 'The Hallway'))

function onKey(e: KeyboardEvent) {
  if (e.key.toLowerCase() !== 'e' || e.ctrlKey || e.metaKey || e.altKey || isTypingTarget(e.target as HTMLElement | null)) return
  const target = targetOf(near.value)
  if (target) choose(target)
}

const storm = useStorm()
const hover = ref(false)
let watcher: ResizeObserver | null = null
onMounted(() => {
  window.addEventListener('keydown', onKey)
  if (stage.value) {
    watcher = new ResizeObserver(([entry]) => {
      if (entry) box.value = { width: entry.contentRect.width, height: entry.contentRect.height }
    })
    watcher.observe(stage.value)
  }
})
onBeforeUnmount(() => { window.removeEventListener('keydown', onKey); watcher?.disconnect(); void disposeGlbs() })

// ---- little animations (still when the player prefers reduced motion)
const calm = computed(() => props.still)
const flicker = computed(() => (calm.value ? 1 : 1 + Math.sin(walker.t.value * 9) * 0.1 + Math.sin(walker.t.value * 23) * 0.06))
const flash = computed(() => (calm.value ? 0 : Math.max(0, Math.sin(walker.t.value * 0.7)) ** 40 * 0.8))
const bob = (phase: number, amount: number) => (calm.value ? 0 : Math.sin(walker.t.value * 2.2 + phase) * amount)
const spin = computed(() => (calm.value ? 0 : walker.t.value * 1.5))
const walkBob = computed(() => (walker.moving.value && !calm.value ? Math.abs(Math.sin(walker.t.value * 11)) * 0.07 : 0))
const pulse = (id: string) => (props.found === id ? 1.6 + (calm.value ? 0 : Math.sin(walker.t.value * 8) * 0.3) : 1)
const ringScale = (id: string): [number, number, number] => { const k = props.speaking.includes(id) ? 1 + bob(2, 0.15) : 1; return [k, k, k] }
const sway = computed<[number, number, number]>(() => {
  if (calm.value) return walker.camPos.value
  const [x, y, z] = walker.camPos.value
  const t = walker.t.value
  return [x + Math.sin(t * 0.25) * 0.35, y + Math.sin(t * 0.31) * 0.12, z + Math.cos(t * 0.2) * 0.2]
})
const breathe = (i: number): [number, number, number] => [1, calm.value ? 1 : 1 + Math.sin(walker.t.value * 1.8 + i) * 0.014, 1]
function yawFor(i: number): number {
  const spot = SUSPECT_SPOTS[i]!
  const p = walker.player.value
  if (Math.hypot(p.x - spot.x, p.z - spot.z) < 4.5) return Math.atan2(p.x - spot.x, p.z - spot.z)
  return calm.value ? 0 : Math.sin(walker.t.value * 0.5 + i * 1.3) * 0.6
}
const glint = (i: number) => {
  const nearIt = near.value?.kind === 'room' && near.value.index === i
  return (nearIt ? 1.5 : 1) * (calm.value ? 1 : 1 + Math.sin(walker.t.value * 3 + i * 2) * 0.22)
}
const CLOUDS = [{ x: -14, y: 11, z: -20, w: 9 }, { x: 2, y: 13, z: -26, w: 12 }, { x: 14, y: 10, z: -18, w: 8 }]
const cloudX = (x0: number) => (calm.value ? x0 : ((x0 + walker.t.value * 0.3 + 32) % 64) - 32)
const ringOn = (id: string, i: number) => props.active.includes(id) || props.speaking.includes(id) || (near.value?.kind === 'suspect' && near.value.index === i)
</script>

<template>
  <div ref="stage" class="stage" :style="{ cursor: hover ? 'pointer' : 'default' }">
    <TresCanvas clear-color="#0d0b14">
      <TresPerspectiveCamera :position="sway" :look-at="walker.camLook.value" :fov="FOV" :near="0.1" :far="90" />
      <TresFog attach="fog" :args="['#0d0b14', 20, 52]" />

      <!-- cool moonlight and ambient fill, then warm practical lights on top -->
      <TresHemisphereLight :args="['#aab8ff', '#4a3a48']" :intensity="1.0 + flash" />
      <TresDirectionalLight :position="[-6, 11, 5]" :intensity="0.9" color="#b9c6ff" />
      <TresPointLight :position="[0, 2.4, 0]" :intensity="14 * flicker" color="#ffd9a0" :distance="12" />
      <TresPointLight :position="[-6.1, 0.9, -3.1]" :intensity="18 * flicker" color="#ff7a2e" :distance="8" />
      <TresPointLight :position="[4.6, 1.6, -3.4]" :intensity="12" color="#ffcf8a" :distance="8" />
      <TresPointLight :position="[-4.5, 2.2, 3.4]" :intensity="10" color="#a8ffd8" :distance="8" />
      <TresPointLight :position="[4, 2.2, 3.4]" :intensity="12" color="#ffe2b0" :distance="8" />

      <MansionStatic />
      <MansionHallProps :t="walker.t.value" :calm="calm" :flash="flash" />

      <!-- storm clouds drifting behind the house -->
      <TresMesh v-for="(c, i) in CLOUDS" :key="`cl${i}`" :position="[cloudX(c.x), c.y, c.z]" :scale="[c.w, 1.2, 3]">
        <TresSphereGeometry :args="[1, 12, 8]" /><TresMeshBasicMaterial color="#1a1730" :transparent="true" :opacity="0.85" :fog="false" />
      </TresMesh>

      <!-- the hearth fire -->
      <TresMesh :position="[-6.7, 0.5, -3.1]" :scale="[1, flicker * 1.2, 1]"><TresConeGeometry :args="[0.22, 0.6, 8]" /><TresMeshBasicMaterial color="#ff8a2e" /></TresMesh>
      <TresMesh :position="[-6.65, 0.4, -2.8]" :scale="[1, flicker * 1.1, 1]"><TresConeGeometry :args="[0.14, 0.4, 8]" /><TresMeshBasicMaterial color="#ffd24a" /></TresMesh>
      <TresMesh :position="[-6.65, 0.35, -3.4]" :scale="[1, flicker, 1]"><TresConeGeometry :args="[0.14, 0.36, 8]" /><TresMeshBasicMaterial color="#ffb040" /></TresMesh>

      <!-- the click-to-walk floor (invisible) -->
      <TresMesh :rotation="[FLAT, 0, 0]" :position="[0, 0.04, 0]" @click="clickFloor">
        <TresPlaneGeometry :args="[14, 10]" />
        <TresMeshBasicMaterial :transparent="true" :opacity="0" :depth-write="false" />
      </TresMesh>

      <!-- search spots: a glint until searched, a gold badge afterwards -->
      <template v-for="(room, i) in props.rooms.slice(0, 4)" :key="`hs${room.id}`">
        <TresMesh :position="[ROOM_HOTSPOTS[i]!.x, 1.75 + bob(i, 0.06), ROOM_HOTSPOTS[i]!.z]" :rotation="[0, spin, 0]"
          :scale="[glint(i) * pulse(room.id), glint(i) * pulse(room.id), glint(i) * pulse(room.id)]">
          <TresOctahedronGeometry :args="[0.14]" />
          <TresMeshStandardMaterial :color="props.searched.includes(room.id) ? '#ffd24a' : '#ffffff'"
            :emissive="props.searched.includes(room.id) ? '#ffb000' : '#9fd0ff'" :emissive-intensity="props.searched.includes(room.id) ? 1.2 : 0.8" />
        </TresMesh>
        <TresMesh :position="[ROOM_HOTSPOTS[i]!.x, 1.0, ROOM_HOTSPOTS[i]!.z]"
          @click="(e) => clickSpot({ kind: 'room', id: room.id }, e)" @pointer-enter="hover = true" @pointer-leave="hover = false">
          <TresBoxGeometry :args="[1.4, 1.4, 1.0]" />
          <TresMeshBasicMaterial :transparent="true" :opacity="0" :depth-write="false" />
        </TresMesh>
      </template>
      <TresMesh v-if="foundIndex >= 0 && burst < 1.6" :rotation="[FLAT, 0, 0]" :position="[ROOM_HOTSPOTS[foundIndex]!.x, 0.9, ROOM_HOTSPOTS[foundIndex]!.z]"
        :scale="[1 + burst * 2.2, 1 + burst * 2.2, 1]">
        <TresRingGeometry :args="[0.5, 0.6, 40]" />
        <TresMeshBasicMaterial color="#ffd24a" :transparent="true" :opacity="Math.max(0, 1 - burst / 1.6)" :depth-write="false" />
      </TresMesh>
      <TresMesh :position="[FILES_SPOT.x, 1.6 + bob(5, 0.05), FILES_SPOT.z]" :rotation="[0, spin, 0]">
        <TresOctahedronGeometry :args="[0.14]" />
        <TresMeshStandardMaterial color="#ffffff" emissive="#9fd0ff" :emissive-intensity="0.8" />
      </TresMesh>
      <TresMesh :position="[FILES_SPOT.x, 1.0, FILES_SPOT.z]" @click="(e) => clickSpot({ kind: 'files', id: 'files' }, e)"
        @pointer-enter="hover = true" @pointer-leave="hover = false">
        <TresBoxGeometry :args="[2.0, 1.4, 1.2]" />
        <TresMeshBasicMaterial :transparent="true" :opacity="0" :depth-write="false" />
      </TresMesh>

      <!-- suspects: each has their own silhouette, breathes, and turns to face you when you come near -->
      <TresGroup v-for="(s, i) in props.suspects.slice(0, 5)" :key="s.id" :position="[SUSPECT_SPOTS[i]!.x, 0, SUSPECT_SPOTS[i]!.z]"
        :rotation="[0, yawFor(i), 0]" :scale="breathe(i)">
        <TresMesh :rotation="[FLAT, 0, 0]" :position="[0, 0.04, 0]"><TresCircleGeometry :args="[0.45, 20]" /><TresMeshBasicMaterial color="#000000" :transparent="true" :opacity="0.35" /></TresMesh>
        <TresMesh v-if="ringOn(s.id, i)" :rotation="[FLAT, 0, 0]" :position="[0, 0.06, 0]" :scale="ringScale(s.id)">
          <TresRingGeometry :args="[0.55, 0.7, 32]" />
          <TresMeshBasicMaterial color="#ffd24a" :transparent="true" :opacity="0.95" />
        </TresMesh>
        <!-- body: a gown for Lady Margaret, a coat for everyone else -->
        <TresMesh v-if="i === 0" :position="[0, 0.55, 0]"><TresConeGeometry :args="[0.46, 1.1, 18]" /><TresMeshStandardMaterial :color="COLORS[0]" /></TresMesh>
        <TresMesh v-else :position="[0, 0.5, 0]">
          <TresCylinderGeometry :args="[0.26, 0.32, 1, 16]" />
          <TresMeshStandardMaterial :color="COLORS[i]" :emissive="props.speaking.includes(s.id) ? COLORS[i] : '#000000'" :emissive-intensity="props.speaking.includes(s.id) ? 0.5 : 0" />
        </TresMesh>
        <TresMesh :position="[0, 1.18, 0]"><TresSphereGeometry :args="[0.23, 16, 16]" /><TresMeshStandardMaterial color="#efd9c4" /></TresMesh>
        <TresMesh :position="[0, 1.16, 0.22]"><TresBoxGeometry :args="[0.06, 0.07, 0.07]" /><TresMeshStandardMaterial color="#e0bfa6" /></TresMesh>
        <!-- accessories -->
        <TresMesh v-if="i === 0" :position="[0, 1.42, 0]" :rotation="[FLAT, 0, 0]"><TresTorusGeometry :args="[0.14, 0.02, 8, 16]" /><TresMeshStandardMaterial color="#ffd24a" emissive="#ffb000" :emissive-intensity="0.6" /></TresMesh>
        <template v-if="i === 1">
          <TresMesh :position="[0, 1.4, 0]"><TresCylinderGeometry :args="[0.3, 0.3, 0.03, 16]" /><TresMeshStandardMaterial color="#1c1a22" /></TresMesh>
          <TresMesh :position="[0, 1.55, 0]"><TresCylinderGeometry :args="[0.17, 0.17, 0.28, 16]" /><TresMeshStandardMaterial color="#1c1a22" /></TresMesh>
          <TresMesh :position="[0, 0.95, 0]" :rotation="[FLAT, 0, 0]"><TresTorusGeometry :args="[0.25, 0.05, 8, 16]" /><TresMeshStandardMaterial color="#b02a37" /></TresMesh>
        </template>
        <template v-if="i === 2">
          <TresMesh :position="[0, 0.45, 0.27]"><TresBoxGeometry :args="[0.34, 0.6, 0.04]" /><TresMeshStandardMaterial color="#f2efe8" /></TresMesh>
          <TresMesh :position="[0, 1.45, -0.05]"><TresSphereGeometry :args="[0.13, 12, 12]" /><TresMeshStandardMaterial color="#d8d8e0" /></TresMesh>
          <TresMesh :position="[0.3, 0.45, 0]"><TresBoxGeometry :args="[0.06, 0.16, 0.06]" /><TresMeshStandardMaterial color="#e0c060" /></TresMesh>
        </template>
        <template v-if="i === 3">
          <TresMesh :position="[0.42, 0.45, 0.1]" :rotation="[0, 0, 0.12]"><TresCylinderGeometry :args="[0.025, 0.025, 0.95, 8]" /><TresMeshStandardMaterial color="#d9c9a0" /></TresMesh>
          <TresMesh :position="[-0.4, 0.12, 0.2]"><TresBoxGeometry :args="[0.3, 0.22, 0.14]" /><TresMeshStandardMaterial color="#5a3a24" /></TresMesh>
        </template>
        <template v-if="i === 4">
          <TresMesh :position="[0.03, 1.42, 0]" :scale="[1.4, 0.45, 1.4]"><TresSphereGeometry :args="[0.2, 14, 10]" /><TresMeshStandardMaterial color="#d93a56" /></TresMesh>
          <TresMesh :position="[0.38, 0.75, 0.12]" :rotation="[FLAT, 0, 0.3]"><TresCylinderGeometry :args="[0.16, 0.16, 0.025, 14]" /><TresMeshStandardMaterial color="#e8d0a0" /></TresMesh>
        </template>
        <!-- click target -->
        <TresMesh :position="[0, 0.9, 0]" @click="(e) => clickSuspect(s.id, e)" @pointer-enter="hover = true" @pointer-leave="hover = false">
          <TresCylinderGeometry :args="[0.6, 0.6, 1.9, 10]" />
          <TresMeshBasicMaterial :transparent="true" :opacity="0" :depth-write="false" />
        </TresMesh>
      </TresGroup>

      <!-- the detective -->
      <TresGroup :position="[walker.player.value.x, walkBob, walker.player.value.z]" :rotation="[0, walker.facing.value, 0]">
        <TresMesh :rotation="[FLAT, 0, 0]" :position="[0, 0.03 - walkBob, 0]"><TresCircleGeometry :args="[0.42, 20]" /><TresMeshBasicMaterial color="#000000" :transparent="true" :opacity="0.4" /></TresMesh>
        <TresMesh :position="[0, 0.5, 0]"><TresCylinderGeometry :args="[0.24, 0.3, 1, 16]" /><TresMeshStandardMaterial color="#9a7a45" /></TresMesh>
        <TresMesh :position="[0, 1.16, 0]"><TresSphereGeometry :args="[0.22, 16, 16]" /><TresMeshStandardMaterial color="#efd9c4" /></TresMesh>
        <TresMesh :position="[0, 1.34, 0]"><TresCylinderGeometry :args="[0.34, 0.34, 0.03, 18]" /><TresMeshStandardMaterial color="#2b2230" /></TresMesh>
        <TresMesh :position="[0, 1.46, 0]"><TresCylinderGeometry :args="[0.17, 0.2, 0.24, 16]" /><TresMeshStandardMaterial color="#2b2230" /></TresMesh>
        <TresMesh :position="[0.3, 0.7, 0.18]" :rotation="[FLAT, 0, 0]"><TresTorusGeometry :args="[0.09, 0.015, 8, 16]" /><TresMeshStandardMaterial color="#ffd24a" emissive="#ffb000" :emissive-intensity="0.5" /></TresMesh>
      </TresGroup>
    </TresCanvas>

    <div class="hud">
      <MiniMap :rooms="props.rooms" :suspects="props.suspects" :searched="props.searched" :player="walker.player.value" :facing="walker.facing.value"
        :room-index="roomIndex" :active="props.active" @go="mapGo" @room="mapRoom" @marker="mapMarker" />
      <p class="here" aria-live="polite">Current Room: <strong>{{ roomName }}</strong></p>
      <button type="button" class="snd" :aria-pressed="!storm.muted.value" @click="storm.toggle()">{{ storm.muted.value ? 'Storm sound off' : 'Storm sound on' }}</button>
    </div>
    <div class="overlay" aria-hidden="true">
      <span v-for="tag in tags" :key="tag.key" :class="['tag', tag.cls]" :style="{ left: `${tag.x}px`, top: `${tag.y}px` }">{{ tag.text }}</span>
      <span v-if="promptAt" class="prompt" :style="{ left: `${promptAt.x}px`, top: `${promptAt.y}px` }">{{ promptAt.text }}<small v-if="promptAt.sub">{{ promptAt.sub }}</small></span>
    </div>
    <p class="sr-only" aria-live="polite">{{ promptAt?.text ?? '' }}</p>
    <p class="controls">Walk: W A S D or arrows · Turn view: Z / C · Interact: E or click · Click the floor to walk</p>
  </div>
</template>

<style scoped>
.stage { position: relative; width: 100%; height: 100%; overflow: hidden; }
.hud { position: absolute; top: 0.6rem; left: 0.6rem; width: clamp(150px, 20%, 230px); z-index: 2; display: grid; gap: 0.3rem; }
.here { margin: 0; font-size: 0.78rem; background: rgba(13, 10, 20, 0.78); border: 1px solid var(--line); border-radius: 8px; padding: 0.2rem 0.55rem; color: var(--muted); }
.here strong { color: var(--text); }
.snd { font: inherit; font-size: 0.72rem; justify-self: start; color: var(--muted); background: rgba(13, 10, 20, 0.78); border: 1px solid var(--line); border-radius: 8px; padding: 0.15rem 0.55rem; cursor: pointer; }
.overlay { position: absolute; inset: 0; pointer-events: none; overflow: hidden; }
.tag { position: absolute; transform: translate(-50%, -100%); white-space: nowrap; font-size: 0.72rem; padding: 0.1rem 0.5rem; border-radius: 999px;
  background: rgba(13, 10, 20, 0.72); color: var(--text); border: 1px solid var(--line); }
.tag.name.speaking { border-color: var(--accent); color: var(--accent); }
.tag.room { color: var(--muted); font-size: 0.68rem; }
.tag.room.found { color: #ffd24a; border-color: #ffd24a; }
.tag.bubble { background: #fff; color: #222; border-color: #fff; font-size: 0.8rem; }
.prompt { position: absolute; transform: translate(-50%, -100%); white-space: nowrap; font-weight: 700; font-size: 0.85rem; padding: 0.3rem 0.8rem; border-radius: 999px;
  background: var(--accent); color: var(--accent-ink); box-shadow: 0 4px 14px rgba(0, 0, 0, 0.5); text-align: center; }
.prompt small { display: block; font-weight: 500; font-size: 0.7rem; opacity: 0.85; }
.controls { position: absolute; left: 0.6rem; bottom: 0.5rem; margin: 0; font-size: 0.72rem; color: var(--muted); background: rgba(13, 10, 20, 0.6); padding: 0.15rem 0.5rem; border-radius: 6px; }
</style>
