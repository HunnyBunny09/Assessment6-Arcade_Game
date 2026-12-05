<script setup lang="ts">
// The unmoving scenery of Blackthorn Manor, in layers: the far night (moon, trees), the building, then the rooms' furnishings.
// It has no inputs, so it is drawn once and not touched again while you walk around.
import { FURNITURE, HALL_BOXES, HALL_FLOOR, ROOM_BOXES, ROOM_FLOOR, WALLS, WALL_HEIGHT } from '~/utils/mansion'
import type { Box } from '~/utils/walk'

const FLAT = -Math.PI / 2
const mid = (a: number, b: number) => (a + b) / 2
const size = (b: Box) => ({ w: b.x2 - b.x1, d: b.z2 - b.z1 })

// far layer: trees ring the house and fade into the fog
const TREES = [[-9, -9], [-6, -10.5], [-2, -9.5], [2.5, -10], [6, -9], [9.5, -10.5], [-10, -3], [-10.5, 2], [-9.5, 6], [10, -2], [10.5, 3],
  [9.5, 7], [-4, 9.5], [4, 10], [0, -13], [-8, -13], [8, -13.5], [-13, -6], [13, -6], [-12, 8]].map(([x, z], i) => {
  const h = 2.6 + (i % 4) * 0.7
  return { x: x!, z: z!, h, r: 0.9 + (i % 3) * 0.25, color: Math.abs(z!) > 9.5 ? '#0b1612' : '#10231c' }
})

// the building: doorways framed with pillars and a lintel
const DOORS = [-4, 4].flatMap((x) => [-1.5, 1.5].map((z) => ({ x, z })))
const PILLARS = DOORS.flatMap((d) => [-0.82, 0.82].map((dx) => ({ x: d.x + dx, z: d.z })))

const WINDOWS_NORTH = [-5, -3, 3, 5].map((x) => ({ x, y: 1.0, z: -4.96, w: 0.95, d: 0.05 }))
const WINDOWS_SIDE = [[-6.96, -3], [-6.96, 3], [6.96, -3], [6.96, 3]].map(([x, z]) => ({ x: x!, y: 1.0, z: z!, w: 0.05, d: 0.95 }))

// framed pictures: [x, y, z, width, height, depth, frame colour, picture colour]
const ART: [number, number, number, number, number, number, string, string][] = [
  [-2.6, 1.0, -4.93, 0.9, 0.6, 0.05, '#c9a24a', '#5a3a6a'], [6.4, 1.0, -4.93, 0.8, 0.6, 0.05, '#c9a24a', '#2a4a6a'],
  [-3.9, 1.0, 4.93, 1.1, 0.6, 0.05, '#c9a24a', '#2f6b4a'], [5.3, 1.5, 4.93, 0.9, 0.5, 0.05, '#c9a24a', '#8a4a2a'],
  [-1.36, 1.0, -2.5, 0.05, 0.6, 0.9, '#c9a24a', '#6a2d3a'], [1.36, 1.0, -2.5, 0.05, 0.6, 0.9, '#c9a24a', '#2d3a6a'],
  [-1.36, 1.0, 2.6, 0.05, 0.6, 0.9, '#c9a24a', '#3a5a3a'], [1.36, 1.0, 2.6, 0.05, 0.6, 0.9, '#c9a24a', '#6a5a2d'],
]
const SCONCES = [[-1.34, 1.35, -1.95], [1.34, 1.35, -1.95], [-1.34, 1.35, 1.95], [1.34, 1.35, 1.95], [-6.95, 1.35, -0.9], [6.95, 1.35, 0.9]] as const

const RUGS = [
  { x: -4.6, z: -2.7, w: 2.6, d: 1.4, color: '#6a2d3a' }, { x: 3.8, z: -3.1, w: 2.4, d: 1.6, color: '#2d4a6a' },
  { x: -4.6, z: 3.3, w: 2.6, d: 1.2, color: '#6b8a74' }, { x: 4, z: 3.2, w: 2.2, d: 1.4, color: '#c9b79a' },
  { x: 0, z: -3.1, w: 1.5, d: 1.8, color: '#7a2f3d' },
]

const BOOK_COLORS = ['#8c2f39', '#2f5d8c', '#c9a24a', '#3d7a52', '#6b3f8c', '#d9d2c0']
const BOOKS = [0, 1, 2].flatMap((row) => Array.from({ length: 16 }, (_, c) => ({
  x: 3.45 + c * 0.15, y: 0.5 + row * 0.42, z: -4.46, h: 0.28 + ((c * 7 + row * 3) % 5) * 0.03, color: BOOK_COLORS[(c + row * 2) % BOOK_COLORS.length]!,
})))
</script>

<template>
  <TresGroup>
    <!-- far night: ground, moon, trees -->
    <TresMesh :rotation="[FLAT, 0, 0]" :position="[0, -0.06, 0]"><TresPlaneGeometry :args="[70, 60]" /><TresMeshStandardMaterial color="#13111c" /></TresMesh>
    <TresMesh :position="[-9, 8, -26]"><TresSphereGeometry :args="[1.6, 24, 24]" /><TresMeshBasicMaterial color="#e8eeff" :fog="false" /></TresMesh>
    <TresMesh :position="[-9, 8, -26.5]"><TresSphereGeometry :args="[3.2, 24, 24]" /><TresMeshBasicMaterial color="#8aa0ff" :transparent="true" :opacity="0.13" :fog="false" /></TresMesh>
    <TresMesh v-for="(tree, i) in TREES" :key="`tree${i}`" :position="[tree.x, tree.h / 2, tree.z]">
      <TresConeGeometry :args="[tree.r, tree.h, 8]" /><TresMeshStandardMaterial :color="tree.color" />
    </TresMesh>

    <!-- the terrace outside the north windows -->
    <TresMesh :position="[0, 0.06, -5.9]"><TresBoxGeometry :args="[5, 0.12, 1.5]" /><TresMeshStandardMaterial color="#6d6878" /></TresMesh>
    <TresMesh :position="[0, 0.35, -6.6]"><TresBoxGeometry :args="[5, 0.08, 0.08]" /><TresMeshStandardMaterial color="#8a8596" /></TresMesh>
    <TresMesh v-for="x in [-2.5, 0, 2.5]" :key="`post${x}`" :position="[x, 0.2, -6.6]"><TresBoxGeometry :args="[0.1, 0.4, 0.1]" /><TresMeshStandardMaterial color="#8a8596" /></TresMesh>
    <TresMesh v-for="x in [-2.2, 2.2]" :key="`urn${x}`" :position="[x, 0.3, -5.5]"><TresCylinderGeometry :args="[0.2, 0.14, 0.4, 10]" /><TresMeshStandardMaterial color="#7a5a48" /></TresMesh>

    <!-- floors -->
    <TresMesh v-for="(b, i) in HALL_BOXES" :key="`h${i}`" :rotation="[FLAT, 0, 0]" :position="[mid(b.x1, b.x2), 0, mid(b.z1, b.z2)]">
      <TresPlaneGeometry :args="[size(b).w, size(b).d]" /><TresMeshStandardMaterial :color="HALL_FLOOR" />
    </TresMesh>
    <TresMesh v-for="(b, i) in ROOM_BOXES" :key="`f${i}`" :rotation="[FLAT, 0, 0]" :position="[mid(b.x1, b.x2), 0.01, mid(b.z1, b.z2)]">
      <TresPlaneGeometry :args="[size(b).w, size(b).d]" /><TresMeshStandardMaterial :color="ROOM_FLOOR[i]" />
    </TresMesh>
    <TresMesh v-for="(r, i) in RUGS" :key="`rug${i}`" :rotation="[FLAT, 0, 0]" :position="[r.x, 0.025, r.z]">
      <TresPlaneGeometry :args="[r.w, r.d]" /><TresMeshStandardMaterial :color="r.color" />
    </TresMesh>

    <!-- walls, each with a darker panelled lower half -->
    <template v-for="(w, i) in WALLS" :key="`w${i}`">
      <TresMesh :position="[mid(w.x1, w.x2), WALL_HEIGHT / 2, mid(w.z1, w.z2)]"><TresBoxGeometry :args="[size(w).w, WALL_HEIGHT, size(w).d]" /><TresMeshStandardMaterial color="#b8abc7" /></TresMesh>
      <TresMesh :position="[mid(w.x1, w.x2), 0.28, mid(w.z1, w.z2)]"><TresBoxGeometry :args="[size(w).w + 0.04, 0.56, size(w).d + 0.06]" /><TresMeshStandardMaterial color="#6d5f7d" /></TresMesh>
    </template>
    <TresMesh :position="[0, WALL_HEIGHT / 2, -5.1]"><TresBoxGeometry :args="[14.4, WALL_HEIGHT, 0.2]" /><TresMeshStandardMaterial color="#a496b4" /></TresMesh>
    <TresMesh :position="[0, WALL_HEIGHT / 2, 5.1]"><TresBoxGeometry :args="[14.4, WALL_HEIGHT, 0.2]" /><TresMeshStandardMaterial color="#a496b4" /></TresMesh>
    <TresMesh :position="[-7.1, WALL_HEIGHT / 2, 0]"><TresBoxGeometry :args="[0.2, WALL_HEIGHT, 10.2]" /><TresMeshStandardMaterial color="#a496b4" /></TresMesh>
    <TresMesh :position="[7.1, WALL_HEIGHT / 2, 0]"><TresBoxGeometry :args="[0.2, WALL_HEIGHT, 10.2]" /><TresMeshStandardMaterial color="#a496b4" /></TresMesh>

    <!-- doorways: pillars and a lintel -->
    <TresMesh v-for="(p, i) in PILLARS" :key="`pil${i}`" :position="[p.x, WALL_HEIGHT / 2 + 0.05, p.z]"><TresBoxGeometry :args="[0.26, WALL_HEIGHT + 0.1, 0.36]" /><TresMeshStandardMaterial color="#e2d8ee" /></TresMesh>
    <TresMesh v-for="(d, i) in DOORS" :key="`lin${i}`" :position="[d.x, 1.62, d.z]"><TresBoxGeometry :args="[1.9, 0.26, 0.36]" /><TresMeshStandardMaterial color="#e2d8ee" /></TresMesh>
    <TresMesh v-for="(c, i) in [[-1.5, -1.5], [1.5, -1.5], [-1.5, 1.5], [1.5, 1.5]]" :key="`col${i}`" :position="[c[0]!, 0.95, c[1]!]">
      <TresCylinderGeometry :args="[0.2, 0.24, 1.9, 14]" /><TresMeshStandardMaterial color="#e2d8ee" />
    </TresMesh>

    <!-- windows with frames, and the storm beyond them -->
    <template v-for="(w, i) in [...WINDOWS_NORTH, ...WINDOWS_SIDE]" :key="`win${i}`">
      <TresMesh :position="[w.x, w.y, w.z]"><TresBoxGeometry :args="[w.w + 0.16, 0.86, w.d + 0.16]" /><TresMeshStandardMaterial color="#4a3a2a" /></TresMesh>
      <TresMesh :position="[w.x, w.y, w.z]"><TresBoxGeometry :args="[w.w, 0.7, w.d]" /><TresMeshStandardMaterial color="#cfe0ff" emissive="#9db7ff" :emissive-intensity="0.9" /></TresMesh>
      <TresMesh :position="[w.x, w.y, w.z]"><TresBoxGeometry :args="[w.w > w.d ? 0.04 : w.w + 0.06, 0.72, w.w > w.d ? w.d + 0.06 : 0.04]" /><TresMeshStandardMaterial color="#4a3a2a" /></TresMesh>
      <TresMesh :position="[w.x, w.y, w.z]"><TresBoxGeometry :args="[w.w > w.d ? w.w : w.w + 0.06, 0.04, w.w > w.d ? w.d + 0.06 : w.d]" /><TresMeshStandardMaterial color="#4a3a2a" /></TresMesh>
    </template>

    <!-- soft contact shadows, then the furniture -->
    <TresMesh v-for="p in FURNITURE" :key="`sh-${p.name}`" :rotation="[FLAT, 0, 0]" :position="[mid(p.box.x1, p.box.x2), 0.035, mid(p.box.z1, p.box.z2)]">
      <TresPlaneGeometry :args="[size(p.box).w + 0.5, size(p.box).d + 0.5]" /><TresMeshBasicMaterial color="#000000" :transparent="true" :opacity="0.28" :depth-write="false" />
    </TresMesh>
    <TresMesh v-for="p in FURNITURE.filter((f) => !f.hidden)" :key="p.name" :position="[mid(p.box.x1, p.box.x2), p.h / 2, mid(p.box.z1, p.box.z2)]">
      <TresBoxGeometry :args="[size(p.box).w, p.h, size(p.box).d]" />
      <TresMeshStandardMaterial :color="p.color" :emissive="p.glow ?? '#000000'" :emissive-intensity="p.glow ? 0.45 : 0" />
    </TresMesh>

    <!-- hearth: stonework and a mantel -->
    <TresMesh :position="[-6.55, 1.4, -3.1]"><TresBoxGeometry :args="[0.9, 0.14, 1.8]" /><TresMeshStandardMaterial color="#8a8190" /></TresMesh>
    <TresMesh :position="[-6.2, 0.2, -3.1]"><TresBoxGeometry :args="[0.2, 0.4, 1.0]" /><TresMeshStandardMaterial color="#2a2028" /></TresMesh>

    <!-- bookshelf books -->
    <TresMesh v-for="(b, i) in BOOKS" :key="`bk${i}`" :position="[b.x, b.y, b.z]"><TresBoxGeometry :args="[0.11, b.h, 0.2]" /><TresMeshStandardMaterial :color="b.color" /></TresMesh>

    <!-- pictures and sconces -->
    <template v-for="(a, i) in ART" :key="`art${i}`">
      <TresMesh :position="[a[0], a[1], a[2]]"><TresBoxGeometry :args="[a[3] + 0.1, a[4] + 0.1, a[5] + 0.03]" /><TresMeshStandardMaterial :color="a[6]" /></TresMesh>
      <TresMesh :position="[a[0], a[1], a[2]]"><TresBoxGeometry :args="[a[3], a[4], a[5] + 0.06]" /><TresMeshStandardMaterial :color="a[7]" emissive="#222222" :emissive-intensity="0.3" /></TresMesh>
    </template>
    <template v-for="(s, i) in SCONCES" :key="`sc${i}`">
      <TresMesh :position="[s[0], s[1], s[2]]"><TresBoxGeometry :args="[0.1, 0.22, 0.1]" /><TresMeshStandardMaterial color="#ffd9a0" emissive="#ffcf8a" :emissive-intensity="1.2" /></TresMesh>
      <TresMesh :position="[s[0], s[1], s[2]]"><TresSphereGeometry :args="[0.28, 12, 12]" /><TresMeshBasicMaterial color="#ffcf8a" :transparent="true" :opacity="0.16" :depth-write="false" /></TresMesh>
    </template>

    <!-- lamps on the side tables, plants, hanging pots, a chandelier -->
    <TresMesh :position="[-2.25, 0.82, -1.95]"><TresCylinderGeometry :args="[0.14, 0.2, 0.24, 12]" /><TresMeshStandardMaterial color="#fff0c8" emissive="#ffd88a" :emissive-intensity="1.0" /></TresMesh>
    <TresMesh :position="[6.55, 0.82, -2.15]"><TresCylinderGeometry :args="[0.14, 0.2, 0.24, 12]" /><TresMeshStandardMaterial color="#fff0c8" emissive="#ffd88a" :emissive-intensity="1.0" /></TresMesh>
    <TresMesh :position="[-2.75, 1.0, 4.45]"><TresConeGeometry :args="[0.4, 1.0, 9]" /><TresMeshStandardMaterial color="#2f7a46" /></TresMesh>
    <TresMesh :position="[-2.7, 0.95, 2.7]"><TresSphereGeometry :args="[0.4, 12, 10]" /><TresMeshStandardMaterial color="#3f9a56" /></TresMesh>
    <TresMesh :position="[-6.0, 0.8, 4.25]"><TresSphereGeometry :args="[0.35, 12, 10]" /><TresMeshStandardMaterial color="#3f8a4e" /></TresMesh>
    <TresMesh v-for="x in [3.2, 4.0, 4.8]" :key="`pot${x}`" :position="[x, 1.35, 1.7]"><TresCylinderGeometry :args="[0.14, 0.1, 0.18, 10]" /><TresMeshStandardMaterial color="#b0a090" /></TresMesh>
    <TresMesh :position="[4, 1.47, 1.7]"><TresBoxGeometry :args="[2.0, 0.03, 0.04]" /><TresMeshStandardMaterial color="#3a2a20" /></TresMesh>
    <TresMesh :position="[0, 2.0, 0]"><TresTorusGeometry :args="[0.5, 0.05, 8, 24]" /><TresMeshStandardMaterial color="#e0c060" emissive="#ffd9a0" :emissive-intensity="0.6" /></TresMesh>
    <TresMesh :position="[-3.7, 0.95, -4.5]"><TresCylinderGeometry :args="[0.05, 0.07, 0.3, 8]" /><TresMeshStandardMaterial color="#e0c060" emissive="#ffcc66" :emissive-intensity="0.5" /></TresMesh>

    <!-- the Conservatory: tinted glass panes along its outer walls, so it feels like a glasshouse -->
    <TresMesh v-for="x in [-6, -4.2, -2.4]" :key="`gl${x}`" :position="[x, 1.0, 4.94]"><TresBoxGeometry :args="[1.5, 1.4, 0.04]" /><TresMeshStandardMaterial color="#9fffd0" :transparent="true" :opacity="0.28" emissive="#4fb88a" :emissive-intensity="0.35" /></TresMesh>
    <TresMesh v-for="z in [2.4, 3.6]" :key="`glw${z}`" :position="[-6.94, 1.0, z]"><TresBoxGeometry :args="[0.04, 1.4, 1.1]" /><TresMeshStandardMaterial color="#9fffd0" :transparent="true" :opacity="0.28" emissive="#4fb88a" :emissive-intensity="0.35" /></TresMesh>
    <!-- the Library: books on the east shelf and a globe -->
    <TresMesh v-for="(r, i) in [0.55, 0.95, 1.35]" :key="`eb${i}`" :position="[6.5, r, -3.5]"><TresBoxGeometry :args="[0.2, 0.26, 1.4]" /><TresMeshStandardMaterial :color="BOOK_COLORS[(i * 2 + 1) % BOOK_COLORS.length]" /></TresMesh>
    <TresMesh :position="[2.7, 0.95, -3.0]"><TresSphereGeometry :args="[0.22, 14, 12]" /><TresMeshStandardMaterial color="#3f6aa0" /></TresMesh>
    <!-- the Study: a high-backed armchair -->
    <TresMesh :position="[-6.1, 1.0, -2.2]"><TresBoxGeometry :args="[0.8, 1.0, 0.14]" /><TresMeshStandardMaterial color="#7a2f3d" /></TresMesh>
    <!-- the Kitchen: a copper pot on the stove -->
    <TresMesh :position="[5.9, 1.15, 1.9]"><TresCylinderGeometry :args="[0.2, 0.17, 0.25, 12]" /><TresMeshStandardMaterial color="#c0743a" /></TresMesh>

    <!-- the clue objects, one in each room -->
    <TresMesh :position="[-4.2, 0.83, -4.5]" :rotation="[0, 0.3, 0]"><TresBoxGeometry :args="[0.5, 0.02, 0.36]" /><TresMeshStandardMaterial color="#f4efe2" /></TresMesh>
    <TresMesh :position="[-4.05, 0.85, -4.45]"><TresCylinderGeometry :args="[0.05, 0.05, 0.02, 10]" /><TresMeshStandardMaterial color="#b02a37" /></TresMesh>
    <TresMesh :position="[4.6, 0.62, -4.42]" :rotation="[0, 0, 1.2]"><TresCylinderGeometry :args="[0.045, 0.06, 0.4, 10]" /><TresMeshStandardMaterial color="#d9a83a" emissive="#b07a10" :emissive-intensity="0.3" /></TresMesh>
    <TresMesh v-for="(b, i) in [[-6.3, 3.55], [-6.0, 3.3], [-5.7, 3.05]]" :key="`boot${i}`" :rotation="[FLAT, 0, 0.5 + i * 0.3]" :position="[b[0]!, 0.04, b[1]!]">
      <TresCircleGeometry :args="[0.17, 12]" /><TresMeshBasicMaterial color="#2b1d12" :transparent="true" :opacity="0.85" />
    </TresMesh>
    <TresMesh :position="[6.65, 0.18, 4.15]"><TresCylinderGeometry :args="[0.2, 0.16, 0.36, 12]" /><TresMeshStandardMaterial color="#2a2a30" /></TresMesh>
    <TresMesh :position="[4.8, 1.25, 4.7]"><TresBoxGeometry :args="[0.34, 0.2, 0.2]" /><TresMeshStandardMaterial color="#5a3a24" /></TresMesh>
  </TresGroup>
</template>
