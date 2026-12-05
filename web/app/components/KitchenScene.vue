<script setup lang="ts">
// The Last Chance Kitchen, explorable. Walk with WASD or the arrow keys, or click the floor. Everything here is visual:
// it only tells the page which station you walked up to. The kitchen service decides every result, and the
// stations only light up from real progress events.
import { onBeforeUnmount, onMounted, ref, toRef, watch } from 'vue'
import { toScreen } from '~/utils/screen'
import { isTypingTarget } from '~/utils/keys'
import type { Crew, KitchenJob } from '~/utils/kitchen'
import { LAYOUT, SPAWN, STATIONS, focusPoint, nearestStation, stationById, standPoint, traySlot, type StationId } from '~/utils/kitchenmap'

const props = defineProps<{
  job: KitchenJob | null; active: Crew | null; plated: boolean; judging: boolean; fridgeOpen: boolean
  focus: { id: StationId; n: number } | null; frame: StationId | null; speaking: StationId | null
  canInteract: boolean; still: boolean
}>()
const emit = defineEmits<{ near: [id: StationId | null]; interact: [id: StationId] }>()

const FOV = 45
const FLAT = -Math.PI / 2
const near = ref<StationId | null>(null)
let pending: StationId | null = null

const stage = ref<HTMLElement | null>(null)
const box = ref({ width: 800, height: 500 })
const tags = ref<{ key: string; x: number; y: number; text: string; cls: string }[]>([])
const promptAt = ref<{ x: number; y: number; text: string } | null>(null)

const CREW_STATION: Record<Crew, StationId> = { inspector: 'inspector', chef: 'chef', nutritionist: 'nutritionist', critic: 'critic' }
const isWorking = (id: StationId) => !!props.active && (CREW_STATION[props.active] === id || (props.active === 'chef' && id === 'nutritionist'))

const walker = useWalker({
  layout: LAYOUT, spawn: SPAWN, still: toRef(props, 'still'),
  onManual: () => { pending = null },
  onFrame: () => {
    const now = nearestStation(walker.player.value)
    const id = now?.id ?? null
    if (id !== near.value) { near.value = id; emit('near', id) }
    if (pending) {
      const s = standPoint(pending)
      if (Math.hypot(s.x - walker.player.value.x, s.z - walker.player.value.z) < 0.5) { const go = pending; pending = null; emit('interact', go) }
    }
    const view = { pos: walker.camPos.value, look: walker.camLook.value, fov: FOV, width: box.value.width, height: box.value.height }
    const out: typeof tags.value = []
    for (const s of STATIONS) {
      const at = toScreen(view, s.spot.x, s.id === 'board' ? 2.6 : s.id === 'fridge' ? 2.6 : 2.15, s.spot.z)
      if (!at.visible) continue
      const cls = props.speaking === s.id ? 'name speaking' : isWorking(s.id) ? 'name working' : 'name'
      out.push({ key: s.id, x: at.x, y: at.y, text: isWorking(s.id) ? `${s.name} · working` : s.name, cls })
    }
    tags.value = out
    if (near.value && props.canInteract) {
      const s = stationById(near.value)
      const at = toScreen(view, s.spot.x, 2.9, s.spot.z)
      promptAt.value = at.visible ? { x: at.x, y: at.y, text: `Press E or click to ${s.verb}` } : null
    } else promptAt.value = null
  },
})

// ---- panel -> scene
watch(() => props.focus, (f) => {
  if (!f) return
  const here = nearestStation(walker.player.value)?.id
  if (here === f.id) { emit('interact', f.id); return }
  pending = f.id
  const s = standPoint(f.id)
  walker.walkTo(s.x, s.z)
})
watch(() => props.frame, (id) => { walker.frameOn(id ? focusPoint(id) : null) }, { immediate: true })

function clickStation(id: StationId, e?: { stopPropagation?: () => void }) {
  e?.stopPropagation?.()
  ;(document.activeElement as HTMLElement | null)?.blur?.()
  if (near.value === id) { emit('interact', id); return }
  const s = standPoint(id)
  pending = id
  walker.walkTo(s.x, s.z)
}
function clickFloor(e?: { point?: { x: number; z: number } }) {
  if (!e?.point) return
  ;(document.activeElement as HTMLElement | null)?.blur?.()
  pending = null
  walker.walkTo(e.point.x, e.point.z)
}
function onKey(e: KeyboardEvent) {
  if (e.key.toLowerCase() !== 'e' || e.ctrlKey || e.metaKey || e.altKey || isTypingTarget(e.target as HTMLElement | null)) return
  if (near.value && props.canInteract) emit('interact', near.value)
}
let watcher: ResizeObserver | null = null
onMounted(() => {
  window.addEventListener('keydown', onKey)
  if (stage.value) {
    watcher = new ResizeObserver(([entry]) => { if (entry) box.value = { width: entry.contentRect.width, height: entry.contentRect.height } })
    watcher.observe(stage.value)
  }
})
onBeforeUnmount(() => { window.removeEventListener('keydown', onKey); watcher?.disconnect() })

// ---- little animations (still when the player prefers reduced motion)
const calm = computed(() => props.still)
const t = computed(() => walker.t.value)
const bob = (phase: number, amount: number) => (calm.value ? 0 : Math.sin(t.value * 2.2 + phase) * amount)
const work = (id: StationId) => (isWorking(id) && !calm.value ? Math.abs(Math.sin(t.value * 6)) * 0.12 : 0)
const spin = computed(() => (calm.value ? 0 : t.value * 1.5))
const walkBob = computed(() => (walker.moving.value && !calm.value ? Math.abs(Math.sin(t.value * 11)) * 0.07 : 0))
const sway = computed<[number, number, number]>(() => {
  if (calm.value) return walker.camPos.value
  const [x, y, z] = walker.camPos.value
  return [x + Math.sin(t.value * 0.25) * 0.3, y + Math.sin(t.value * 0.31) * 0.1, z + Math.cos(t.value * 0.2) * 0.2]
})
function yawFor(id: StationId): number {
  const s = stationById(id)
  const p = walker.player.value
  if (Math.hypot(p.x - s.spot.x, p.z - s.spot.z) < 5) return Math.atan2(p.x - s.spot.x, p.z - s.spot.z)
  return 0
}
const fridgeSwing = computed(() => (props.fridgeOpen || near.value === 'fridge' ? -1.2 : 0))
const steam = (i: number) => { const k = ((t.value * 0.5 + i * 0.33) % 1); return { y: 0.9 + k * 1.2, s: 0.18 + k * 0.2, o: isWorking('chef') && !calm.value ? 0.5 * (1 - k) : 0 } }
const ringOn = (id: StationId) => near.value === id || isWorking(id) || props.speaking === id

const trays = computed(() => {
  const j = props.job
  if (!j) return []
  const rows: { key: string; p: { x: number; z: number }; color: string }[] = []
  j.usable.forEach((n, i) => rows.push({ key: `u${n}`, p: traySlot('accepted', i), color: '#b7e65a' }))
  j.rejected.forEach((n, i) => rows.push({ key: `r${n}`, p: traySlot('rejected', i), color: '#ff6b5a' }))
  j.setAside.forEach((n, i) => rows.push({ key: `s${n}`, p: traySlot('aside', i), color: '#ffc15a' }))
  return rows
})
const COLORS: Record<string, string> = { host: '#ff783d', inspector: '#1f5f5a', chef: '#fbf7f0', nutritionist: '#3f8f3a', critic: '#151515' }
const PEOPLE = STATIONS.filter((s) => s.id !== 'board' && s.id !== 'fridge')
</script>

<template>
  <div ref="stage" class="stage">
    <TresCanvas clear-color="#16110e">
      <TresPerspectiveCamera :position="sway" :look-at="walker.camLook.value" :fov="FOV" :near="0.1" :far="90" />
      <TresFog attach="fog" :args="['#16110e', 24, 60]" />
      <TresHemisphereLight :args="['#ffe6c4', '#3a2a20']" :intensity="1.15" />
      <TresDirectionalLight :position="[-5, 12, 8]" :intensity="0.8" color="#ffe0b0" />
      <TresPointLight :position="[0, 3.2, 0]" :intensity="16" color="#ffbf80" :distance="14" />
      <TresPointLight :position="[-5.6, 3, -3]" :intensity="10" color="#ff9a5a" :distance="9" />
      <TresPointLight :position="[5.9, 3, -3.5]" :intensity="10" color="#cfe8ff" :distance="9" />
      <TresPointLight :position="[0, 3.4, 4.3]" :intensity="props.judging ? 40 : 14" :color="props.judging ? '#ffe9a8' : '#ffd9a8'" :distance="10" />

      <!-- floor, back wall and side walls -->
      <TresMesh :rotation="[FLAT, 0, 0]" :position="[0, 0, 0]"><TresPlaneGeometry :args="[16, 12]" /><TresMeshStandardMaterial color="#3b3430" /></TresMesh>
      <TresMesh :rotation="[FLAT, 0, 0]" :position="[0, 0.01, 0]"><TresRingGeometry :args="[4.2, 4.35, 48]" /><TresMeshBasicMaterial color="#ff783d" :transparent="true" :opacity="0.5" /></TresMesh>
      <TresMesh :position="[0, 1.6, -6.1]"><TresBoxGeometry :args="[16, 3.2, 0.2]" /><TresMeshStandardMaterial color="#2c2420" /></TresMesh>
      <TresMesh :position="[-8.1, 1.6, 0]"><TresBoxGeometry :args="[0.2, 3.2, 12]" /><TresMeshStandardMaterial color="#2a221e" /></TresMesh>
      <TresMesh :position="[8.1, 1.6, 0]"><TresBoxGeometry :args="[0.2, 3.2, 12]" /><TresMeshStandardMaterial color="#2a221e" /></TresMesh>
      <!-- pendant lamps -->
      <TresMesh v-for="x in [-5, 0, 5]" :key="`lamp${x}`" :position="[x, 3.0, 0]"><TresConeGeometry :args="[0.5, 0.35, 16]" /><TresMeshStandardMaterial color="#1a1a1a" emissive="#ffb878" :emissive-intensity="0.7" /></TresMesh>

      <!-- invisible click-to-walk floor -->
      <TresMesh :rotation="[FLAT, 0, 0]" :position="[0, 0.04, 0]" @click="clickFloor"><TresPlaneGeometry :args="[16, 12]" /><TresMeshBasicMaterial :transparent="true" :opacity="0" :depth-write="false" /></TresMesh>

      <!-- host desk -->
      <TresMesh :position="[-5.6, 0.45, -3.7]"><TresBoxGeometry :args="[2.2, 0.9, 0.8]" /><TresMeshStandardMaterial color="#ff783d" /></TresMesh>
      <TresMesh :position="[-5.6, 0.95, -3.7]"><TresBoxGeometry :args="[2.3, 0.08, 0.9]" /><TresMeshStandardMaterial color="#f5f1ea" /></TresMesh>
      <!-- challenge board -->
      <TresMesh :position="[0, 1.7, -5.85]"><TresBoxGeometry :args="[3.2, 1.7, 0.12]" /><TresMeshStandardMaterial color="#1d2a1a" emissive="#35552d" :emissive-intensity="0.35" /></TresMesh>
      <TresMesh :position="[0, 1.7, -5.77]"><TresBoxGeometry :args="[3.3, 1.8, 0.04]" /><TresMeshStandardMaterial color="#b98a4a" /></TresMesh>
      <TresMesh v-for="n in 5" :key="`line${n}`" :position="[-1.2 + (n - 1) * 0.1, 2.15 - n * 0.2 + 0.2, -5.74]"><TresBoxGeometry :args="[1.6 - (n % 2) * 0.5, 0.05, 0.02]" /><TresMeshBasicMaterial color="#eaf2d8" /></TresMesh>
      <!-- fridge with a door that swings open -->
      <TresMesh :position="[5.9, 1.1, -5.3]"><TresBoxGeometry :args="[1.9, 2.2, 1.1]" /><TresMeshStandardMaterial color="#d9e2ee" /></TresMesh>
      <TresMesh v-if="props.fridgeOpen || near === 'fridge'" :position="[5.9, 1.1, -4.78]"><TresBoxGeometry :args="[1.6, 1.9, 0.02]" /><TresMeshBasicMaterial color="#fff7d6" /></TresMesh>
      <TresGroup :position="[5.0, 1.1, -4.72]" :rotation="[0, fridgeSwing, 0]"><TresMesh :position="[0.9, 0, 0]"><TresBoxGeometry :args="[1.8, 2.1, 0.08]" /><TresMeshStandardMaterial color="#c8d4e4" /></TresMesh><TresMesh :position="[1.6, 0.1, 0.07]"><TresBoxGeometry :args="[0.06, 0.7, 0.06]" /><TresMeshStandardMaterial color="#555" /></TresMesh></TresGroup>
      <!-- inspector counter and the three trays -->
      <TresMesh :position="[-6.4, 0.5, 1.8]"><TresBoxGeometry :args="[1.2, 1, 2.6]" /><TresMeshStandardMaterial color="#6a7f7c" /></TresMesh>
      <TresMesh v-for="tray in [{ n: 'a', p: traySlot('accepted', 0), c: '#2d4a1c' }, { n: 'r', p: traySlot('rejected', 0), c: '#4a1c1c' }, { n: 's', p: traySlot('aside', 0), c: '#4a3a1c' }]" :key="`tray${tray.n}`" :position="[tray.p.x + 0.5, 0.04, tray.p.z + 0.17]">
        <TresBoxGeometry :args="[1.5, 0.06, 0.9]" /><TresMeshStandardMaterial :color="tray.c" />
      </TresMesh>
      <TresMesh v-for="item in trays" :key="item.key" :position="[item.p.x, 0.2 + bob(item.p.x, 0.03), item.p.z]" :rotation="[0, spin, 0]">
        <TresSphereGeometry :args="[0.13, 12, 10]" /><TresMeshStandardMaterial :color="item.color" :emissive="item.color" :emissive-intensity="0.25" />
      </TresMesh>
      <!-- Marco's island and stove -->
      <TresMesh :position="[0, 0.45, -0.2]"><TresBoxGeometry :args="[3, 0.9, 1.4]" /><TresMeshStandardMaterial color="#555b66" /></TresMesh>
      <TresMesh :position="[0, 0.92, -0.2]"><TresBoxGeometry :args="[3.1, 0.06, 1.5]" /><TresMeshStandardMaterial color="#cfd3da" /></TresMesh>
      <TresMesh :position="[-0.5, 1.12, -0.2]"><TresCylinderGeometry :args="[0.34, 0.3, 0.38, 16]" /><TresMeshStandardMaterial color="#2a2a2a" /></TresMesh>
      <TresMesh :position="[-0.5, 0.97, -0.2]"><TresCylinderGeometry :args="[0.42, 0.42, 0.05, 16]" /><TresMeshBasicMaterial :color="isWorking('chef') ? '#ff6a2e' : '#222'" /></TresMesh>
      <TresMesh v-for="i in 3" :key="`st${i}`" :position="[-0.5 + (i - 2) * 0.08, steam(i).y + 0.2, -0.2]" :scale="[steam(i).s, steam(i).s, steam(i).s]">
        <TresSphereGeometry :args="[1, 8, 8]" /><TresMeshBasicMaterial color="#ffffff" :transparent="true" :opacity="steam(i).o" :depth-write="false" />
      </TresMesh>
      <TresMesh :position="[0.7, 1.0, -0.2]"><TresBoxGeometry :args="[0.7, 0.04, 0.4]" /><TresMeshStandardMaterial color="#a0724a" /></TresMesh>
      <!-- Dr. Olivia's desk with a hologram -->
      <TresMesh :position="[6.5, 0.45, 1.4]"><TresBoxGeometry :args="[1.2, 0.9, 2.4]" /><TresMeshStandardMaterial color="#c9d8bf" /></TresMesh>
      <TresMesh :position="[6.4, 1.5 + bob(1, 0.06), 1.4]" :rotation="[0, spin * 0.5, 0]"><TresBoxGeometry :args="[0.05, 0.7, 0.9]" /><TresMeshBasicMaterial color="#8dffb0" :transparent="true" :opacity="isWorking('nutritionist') ? 0.75 : 0.25" /></TresMesh>
      <!-- the judging table -->
      <TresMesh :position="[0, 0.45, 4.3]"><TresBoxGeometry :args="[3, 0.9, 1]" /><TresMeshStandardMaterial color="#1d1d1d" /></TresMesh>
      <TresMesh :position="[0, 0.93, 4.3]"><TresBoxGeometry :args="[3.1, 0.06, 1.1]" /><TresMeshStandardMaterial color="#8a1f2a" /></TresMesh>
      <TresMesh :rotation="[FLAT, 0, 0]" :position="[0, 0.02, 4.3]"><TresCircleGeometry :args="[props.judging ? 2.4 : 1.7, 32]" /><TresMeshBasicMaterial color="#ffe9a8" :transparent="true" :opacity="props.judging ? 0.22 : 0.08" :depth-write="false" /></TresMesh>
      <template v-if="props.plated">
        <TresMesh :position="[0, 1.0 + bob(2, 0.02), 4.0]"><TresCylinderGeometry :args="[0.42, 0.36, 0.05, 24]" /><TresMeshStandardMaterial color="#ffffff" /></TresMesh>
        <TresMesh :position="[0, 1.12 + bob(2, 0.02), 4.0]" :scale="[1, 0.55, 1]"><TresSphereGeometry :args="[0.28, 16, 12]" /><TresMeshStandardMaterial color="#e8a24a" emissive="#c8741a" :emissive-intensity="0.3" /></TresMesh>
        <TresMesh :position="[0.12, 1.22, 4.0]"><TresSphereGeometry :args="[0.08, 8, 8]" /><TresMeshStandardMaterial color="#8fc43c" /></TresMesh>
      </template>

      <!-- the crew: each has their own colours, bounces while working, and turns to face you when you come near -->
      <TresGroup v-for="s in PEOPLE" :key="s.id" :position="[s.spot.x, work(s.id), s.spot.z]" :rotation="[0, yawFor(s.id), 0]">
        <TresMesh :rotation="[FLAT, 0, 0]" :position="[0, 0.04, 0]"><TresCircleGeometry :args="[0.45, 20]" /><TresMeshBasicMaterial color="#000000" :transparent="true" :opacity="0.35" /></TresMesh>
        <TresMesh v-if="ringOn(s.id)" :rotation="[FLAT, 0, 0]" :position="[0, 0.06, 0]"><TresRingGeometry :args="[0.55, 0.7, 32]" /><TresMeshBasicMaterial :color="isWorking(s.id) ? '#b7e65a' : '#ffb27a'" :transparent="true" :opacity="0.95" /></TresMesh>
        <TresMesh :position="[0, 0.5, 0]"><TresCylinderGeometry :args="[0.26, 0.34, 1, 16]" /><TresMeshStandardMaterial :color="COLORS[s.id]" /></TresMesh>
        <TresMesh :position="[0, 1.18, 0]"><TresSphereGeometry :args="[0.23, 16, 16]" /><TresMeshStandardMaterial :color="s.id === 'chef' ? '#c98a62' : '#e6bf9e'" /></TresMesh>
        <TresMesh :position="[0, 1.16, 0.22]"><TresBoxGeometry :args="[0.06, 0.07, 0.07]" /><TresMeshStandardMaterial color="#d8a98a" /></TresMesh>
        <template v-if="s.id === 'chef'"><TresMesh :position="[0, 1.62, 0]"><TresCylinderGeometry :args="[0.22, 0.2, 0.36, 16]" /><TresMeshStandardMaterial color="#ffffff" /></TresMesh><TresMesh :position="[0, 1.84, 0]"><TresSphereGeometry :args="[0.26, 14, 12]" /><TresMeshStandardMaterial color="#ffffff" /></TresMesh></template>
        <template v-else-if="s.id === 'inspector'"><TresMesh :position="[0, 1.42, 0]"><TresCylinderGeometry :args="[0.27, 0.27, 0.16, 16]" /><TresMeshStandardMaterial color="#12312f" /></TresMesh><TresMesh :position="[0, 1.38, 0.28]" :rotation="[FLAT, 0, 0]"><TresCylinderGeometry :args="[0.2, 0.2, 0.03, 12]" /><TresMeshStandardMaterial color="#12312f" /></TresMesh><TresMesh :position="[0.32, 0.8, 0.2]"><TresBoxGeometry :args="[0.28, 0.38, 0.04]" /><TresMeshStandardMaterial color="#e6dccb" /></TresMesh></template>
        <template v-else-if="s.id === 'nutritionist'"><TresMesh :position="[0, 1.4, -0.05]"><TresSphereGeometry :args="[0.17, 12, 12]" /><TresMeshStandardMaterial color="#5a3720" /></TresMesh><TresMesh :position="[0.3, 0.8, 0.2]"><TresBoxGeometry :args="[0.26, 0.34, 0.04]" /><TresMeshStandardMaterial color="#e9ffd0" /></TresMesh></template>
        <template v-else-if="s.id === 'critic'"><TresMesh :position="[0, 1.38, -0.02]"><TresSphereGeometry :args="[0.2, 12, 12]" /><TresMeshStandardMaterial color="#d6d6d6" /></TresMesh><TresMesh :position="[0, 0.85, 0.3]"><TresBoxGeometry :args="[0.08, 0.5, 0.03]" /><TresMeshStandardMaterial color="#c0233d" /></TresMesh></template>
        <template v-else><TresMesh :position="[0, 1.4, 0]"><TresSphereGeometry :args="[0.2, 12, 12]" /><TresMeshStandardMaterial color="#3a2418" /></TresMesh><TresMesh :position="[0.34, 0.9, 0.2]"><TresCylinderGeometry :args="[0.04, 0.04, 0.4, 8]" /><TresMeshStandardMaterial color="#444" /></TresMesh><TresMesh :position="[0.34, 1.15, 0.2]"><TresSphereGeometry :args="[0.08, 8, 8]" /><TresMeshStandardMaterial color="#ddd" /></TresMesh></template>
      </TresGroup>

      <!-- click targets for every station -->
      <TresMesh v-for="s in STATIONS" :key="`hit${s.id}`" :position="[(s.box.x1 + s.box.x2) / 2, 1.0, (s.box.z1 + s.box.z2) / 2]" @click="(e) => clickStation(s.id, e)">
        <TresBoxGeometry :args="[s.box.x2 - s.box.x1 + 0.8, 2.2, s.box.z2 - s.box.z1 + 0.8]" /><TresMeshBasicMaterial :transparent="true" :opacity="0" :depth-write="false" />
      </TresMesh>

      <!-- the contestant -->
      <TresGroup :position="[walker.player.value.x, walkBob, walker.player.value.z]" :rotation="[0, walker.facing.value, 0]">
        <TresMesh :rotation="[FLAT, 0, 0]" :position="[0, 0.03 - walkBob, 0]"><TresCircleGeometry :args="[0.42, 20]" /><TresMeshBasicMaterial color="#000000" :transparent="true" :opacity="0.4" /></TresMesh>
        <TresMesh :position="[0, 0.5, 0]"><TresCylinderGeometry :args="[0.24, 0.3, 1, 16]" /><TresMeshStandardMaterial color="#ff783d" /></TresMesh>
        <TresMesh :position="[0, 1.16, 0]"><TresSphereGeometry :args="[0.22, 16, 16]" /><TresMeshStandardMaterial color="#efd0b0" /></TresMesh>
        <TresMesh :position="[0, 1.4, 0]"><TresCylinderGeometry :args="[0.2, 0.2, 0.16, 16]" /><TresMeshStandardMaterial color="#b7e65a" /></TresMesh>
      </TresGroup>
    </TresCanvas>

    <div class="overlay" aria-hidden="true">
      <span v-for="tag in tags" :key="tag.key" :class="['tag', tag.cls]" :style="{ left: `${tag.x}px`, top: `${tag.y}px` }">{{ tag.text }}</span>
      <span v-if="promptAt" class="prompt" :style="{ left: `${promptAt.x}px`, top: `${promptAt.y}px` }">{{ promptAt.text }}</span>
    </div>
    <p class="sr-only" aria-live="polite">{{ promptAt?.text ?? '' }}</p>
    <p class="controls">Walk: W A S D or arrows · Turn view: Z / C · Interact: E or click · Click the floor to walk</p>
  </div>
</template>

<style scoped>
.stage { position: relative; width: 100%; height: 100%; overflow: hidden; }
.overlay { position: absolute; inset: 0; pointer-events: none; overflow: hidden; }
.tag { position: absolute; transform: translate(-50%, -100%); white-space: nowrap; font-size: 0.72rem; padding: 0.15rem 0.6rem; border-radius: 999px; background: rgba(20, 20, 20, 0.75); color: var(--text); }
.tag.speaking { background: var(--accent); color: var(--accent-ink); font-weight: 700; }
.tag.working { background: var(--accent-2); color: var(--accent-ink); font-weight: 700; }
.prompt { position: absolute; transform: translate(-50%, -100%); white-space: nowrap; font-weight: 700; font-size: 0.85rem; padding: 0.35rem 0.9rem; border-radius: 999px; background: var(--accent); color: var(--accent-ink); box-shadow: 0 4px 14px rgba(0, 0, 0, 0.5); }
.controls { position: absolute; left: 0.6rem; bottom: 0.5rem; margin: 0; font-size: 0.72rem; color: var(--muted); background: rgba(20, 20, 20, 0.7); padding: 0.2rem 0.6rem; border-radius: 999px; }
</style>
