<script setup lang="ts">
// A small plan of the manor: rooms, you (with the way you face), the suspects, and which clue spots are still unsearched.
// Click a room or the hallway to walk there; click a marker to go to it.
import type { Named } from '~/utils/mystery'
import { SUSPECT_COLORS } from '~/utils/mystery'
import { FILES_SPOT, HALL_BOXES, ROOM_BOXES, ROOM_FLOOR, ROOM_HOTSPOTS, SUSPECT_SPOTS, type SceneTarget } from '~/utils/mansion'

const props = defineProps<{
  rooms: Named[]; suspects: Named[]; searched: string[]
  player: { x: number; z: number }; facing: number; roomIndex: number; active: string[]
}>()
const emit = defineEmits<{ go: [point: { x: number; z: number }]; room: [index: number]; marker: [target: SceneTarget] }>()

function clickMap(e: MouseEvent) {
  const svg = e.currentTarget as SVGSVGElement
  const box = svg.getBoundingClientRect()
  if (!box.width || !box.height) return
  emit('go', { x: -7 + ((e.clientX - box.left) / box.width) * 14, z: -5 + ((e.clientY - box.top) / box.height) * 10 })
}
const arrow = computed(() => `translate(${props.player.x} ${props.player.z}) rotate(${(-props.facing * 180) / Math.PI})`)
const searchedRoom = (i: number) => !!props.rooms[i] && props.searched.includes(props.rooms[i]!.id)
</script>
<template>
  <svg class="map" viewBox="-7.4 -5.4 14.8 10.8" role="img" aria-label="Map of the manor" @click="clickMap">
    <rect x="-7.4" y="-5.4" width="14.8" height="10.8" rx="0.5" class="back" />
    <rect v-for="(b, i) in HALL_BOXES" :key="`h${i}`" :x="b.x1" :y="b.z1" :width="b.x2 - b.x1" :height="b.z2 - b.z1" class="hall" />
    <rect v-for="(b, i) in ROOM_BOXES" :key="`r${i}`" :x="b.x1" :y="b.z1" :width="b.x2 - b.x1" :height="b.z2 - b.z1"
      :fill="ROOM_FLOOR[i]" class="room" :class="{ here: props.roomIndex === i }" @click.stop="emit('room', i)" />
    <text v-for="(b, i) in ROOM_BOXES" :key="`t${i}`" :x="(b.x1 + b.x2) / 2" :y="b.z1 + 0.95" class="label">{{ props.rooms[i]?.name ?? '' }}</text>

    <!-- clue spots: hollow while unsearched, gold once found -->
    <g v-for="(h, i) in ROOM_HOTSPOTS" :key="`c${i}`" class="marker" @click.stop="props.rooms[i] && emit('marker', { kind: 'room', id: props.rooms[i]!.id })">
      <rect :x="h.x - 0.32" :y="h.z - 0.32" width="0.64" height="0.64" :transform="`rotate(45 ${h.x} ${h.z})`" :class="searchedRoom(i) ? 'clue found' : 'clue'" />
    </g>
    <rect :x="FILES_SPOT.x - 0.3" :y="FILES_SPOT.z - 0.3" width="0.6" height="0.6" class="files marker" @click.stop="emit('marker', { kind: 'files', id: 'files' })" />

    <circle v-for="(s, i) in SUSPECT_SPOTS" :key="`s${i}`" :cx="s.x" :cy="s.z" :r="props.active.includes(props.suspects[i]?.id ?? '') ? 0.55 : 0.4"
      :fill="SUSPECT_COLORS[i]" class="marker person" @click.stop="props.suspects[i] && emit('marker', { kind: 'suspect', id: props.suspects[i]!.id })">
      <title>{{ props.suspects[i]?.name }}</title>
    </circle>

    <polygon points="0,0.7 -0.45,-0.5 0.45,-0.5" :transform="arrow" class="me" />
  </svg>
</template>
<style scoped>
.map { width: 100%; display: block; cursor: crosshair; }
.back { fill: rgba(10, 8, 16, 0.78); stroke: var(--line); stroke-width: 0.08; }
.hall { fill: #3a3348; }
.room { stroke: #0d0b14; stroke-width: 0.1; opacity: 0.75; cursor: pointer; }
.room.here { stroke: var(--accent); stroke-width: 0.22; opacity: 1; }
.label { font-size: 0.6px; fill: #f0e8ff; text-anchor: middle; pointer-events: none; opacity: 0.85; }
.marker { cursor: pointer; }
.clue { fill: rgba(255, 255, 255, 0.08); stroke: #fff; stroke-width: 0.12; }
.clue.found { fill: #ffd24a; stroke: #ffb000; }
.files { fill: #5fd0c0; stroke: #fff; stroke-width: 0.08; }
.person { stroke: #0d0b14; stroke-width: 0.1; }
.me { fill: #36d6ff; stroke: #fff; stroke-width: 0.1; pointer-events: none; }
</style>
