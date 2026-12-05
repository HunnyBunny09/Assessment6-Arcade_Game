<script setup lang="ts">
// The Grand Hall (the game's hallway): staircase, chandelier, grandfather clock, portraits, console tables, rainy windows.
// Every item is a GlbProp: the real model if public/models/hall has it, otherwise the procedural stand-in below.
// PLACEHOLDER ART: these stand-ins are hand-built shapes and painted canvases, not production models.
// Decorative only: nothing here is evidence, and the game service decides everything that matters.
import type { Texture } from '~/utils/textures'
import { modelById, modelsIn } from '~/utils/models'
import { HALL_BOXES } from '~/utils/mansion'
import { planks, portrait, rain } from '~/utils/textures'

const props = defineProps<{ t: number; calm: boolean; flash: number }>()
const FLAT = -Math.PI / 2
const mid = (a: number, b: number) => (a + b) / 2

const floorTex = shallowRef<Texture[]>([])
const rainTex = shallowRef<Texture | null>(null)
const paintings = shallowRef<Texture[]>([])
onMounted(() => {
  floorTex.value = HALL_BOXES.map((b) => planks(b.x2 - b.x1, b.z2 - b.z1))
  rainTex.value = rain()
  paintings.value = [0, 1, 2].map(portrait)
})
onBeforeUnmount(() => { for (const t of [...floorTex.value, ...paintings.value, rainTex.value]) t?.dispose() })

const spec = (id: string) => modelById(id)!
const steps = Array.from({ length: 7 }, (_, n) => ({ z: 2.4 + n * 0.4, h: 0.2 * (n + 1) }))
const posts = [-1.3, 1.3]
const arms = Array.from({ length: 6 }, (_, i) => ({ a: (i / 6) * Math.PI * 2 }))
const flameSize = (i: number) => (props.calm ? 1 : 1 + Math.sin(props.t * 9 + i * 1.7) * 0.18)
const rainShift = computed(() => (props.calm ? 0 : -(props.t * 0.5) % 1))
watch(rainShift, (v) => { if (rainTex.value) rainTex.value.offset.y = v })
const hands = computed(() => { void props.t; const d = new Date(); return { min: -(d.getMinutes() / 60) * Math.PI * 2, hour: -(((d.getHours() % 12) + d.getMinutes() / 60) / 12) * Math.PI * 2 } })
const pendulum = computed(() => (props.calm ? 0 : Math.sin(props.t * 3.1) * 0.25))
const glass = computed(() => 0.55 + props.flash * 1.2)
const WOOD = '#3b2418'
</script>
<template>
  <TresGroup>
    <!-- polished floorboards over the hall floor -->
    <template v-if="floorTex.length">
      <TresMesh v-for="(b, i) in HALL_BOXES" :key="`hf${i}`" :rotation="[FLAT, 0, 0]" :position="[mid(b.x1, b.x2), 0.012, mid(b.z1, b.z2)]">
        <TresPlaneGeometry :args="[b.x2 - b.x1, b.z2 - b.z1]" /><TresMeshStandardMaterial :map="floorTex[i]" :roughness="0.35" :metalness="0.08" />
      </TresMesh>
    </template>

    <!-- grand staircase with a red runner, balusters and newel posts -->
    <MansionGlbProp :spec="spec('staircase')">
      <TresGroup :position="[0, 0, -3.6]">
        <TresMesh v-for="(s, n) in steps" :key="`st${n}`" :position="[0, s.h / 2, s.z]"><TresBoxGeometry :args="[2.8, s.h, 0.4]" /><TresMeshStandardMaterial :color="WOOD" :roughness="0.5" /></TresMesh>
        <TresMesh v-for="(s, n) in steps" :key="`ru${n}`" :position="[0, s.h + 0.008, s.z]"><TresBoxGeometry :args="[1.5, 0.016, 0.4]" /><TresMeshStandardMaterial color="#7a1f2b" :roughness="0.9" /></TresMesh>
        <template v-for="x in posts" :key="`rail${x}`">
          <TresMesh :position="[x, 1.15, 3.8]" :rotation="[0.5, 0, 0]"><TresBoxGeometry :args="[0.07, 0.07, 3.4]" /><TresMeshStandardMaterial color="#2a190f" :roughness="0.4" /></TresMesh>
          <TresMesh v-for="(s, n) in steps" :key="`ba${x}${n}`" :position="[x, s.h + 0.35, s.z]"><TresCylinderGeometry :args="[0.025, 0.025, 0.7, 8]" /><TresMeshStandardMaterial color="#2a190f" /></TresMesh>
          <TresMesh :position="[x, 0.7, 2.25]"><TresBoxGeometry :args="[0.14, 1.4, 0.14]" /><TresMeshStandardMaterial color="#2a190f" :roughness="0.4" /></TresMesh>
          <TresMesh :position="[x, 1.45, 2.25]"><TresSphereGeometry :args="[0.1, 12, 12]" /><TresMeshStandardMaterial color="#c9a24a" :metalness="0.7" :roughness="0.3" /></TresMesh>
        </template>
        <TresMesh :position="[0, 0.9, 4.98]"><TresBoxGeometry :args="[1.1, 1.5, 0.04]" /><TresMeshBasicMaterial color="#05030a" /></TresMesh>
      </TresGroup>
    </MansionGlbProp>

    <!-- chandelier: a brass ring with six candle flames, hung on a chain -->
    <MansionGlbProp :spec="spec('chandelier')">
      <TresMesh :position="[0, 0.55, 0]"><TresCylinderGeometry :args="[0.015, 0.015, 1.1, 6]" /><TresMeshStandardMaterial color="#8a7340" :metalness="0.8" :roughness="0.35" /></TresMesh>
      <TresMesh :rotation="[Math.PI / 2, 0, 0]"><TresTorusGeometry :args="[0.55, 0.03, 8, 32]" /><TresMeshStandardMaterial color="#c9a24a" :metalness="0.85" :roughness="0.3" /></TresMesh>
      <TresMesh :rotation="[Math.PI / 2, 0, 0]" :position="[0, -0.12, 0]"><TresTorusGeometry :args="[0.28, 0.02, 8, 24]" /><TresMeshStandardMaterial color="#c9a24a" :metalness="0.85" :roughness="0.3" /></TresMesh>
      <TresMesh :position="[0, -0.24, 0]"><TresSphereGeometry :args="[0.07, 12, 12]" /><TresMeshStandardMaterial color="#c9a24a" :metalness="0.85" :roughness="0.3" /></TresMesh>
      <template v-for="(a, i) in arms" :key="`ar${i}`">
        <TresMesh :position="[Math.cos(a.a) * 0.55, 0.12, Math.sin(a.a) * 0.55]"><TresCylinderGeometry :args="[0.025, 0.025, 0.22, 8]" /><TresMeshStandardMaterial color="#efe6cf" /></TresMesh>
        <TresMesh :position="[Math.cos(a.a) * 0.55, 0.28 * flameSize(i), Math.sin(a.a) * 0.55]" :scale="[1, flameSize(i), 1]"><TresSphereGeometry :args="[0.045, 8, 8]" /><TresMeshBasicMaterial color="#ffd27a" /></TresMesh>
        <TresMesh :position="[Math.cos(a.a) * 0.4, -0.2, Math.sin(a.a) * 0.4]"><TresOctahedronGeometry :args="[0.04]" /><TresMeshStandardMaterial color="#e8f4ff" emissive="#9fd0ff" :emissive-intensity="0.35" /></TresMesh>
      </template>
    </MansionGlbProp>

    <!-- grandfather clock, with hands that show the real time and a swinging pendulum -->
    <MansionGlbProp :spec="spec('grandfather-clock')">
      <TresMesh :position="[0, 0.35, 0]"><TresBoxGeometry :args="[0.4, 0.7, 0.36]" /><TresMeshStandardMaterial :color="WOOD" :roughness="0.4" /></TresMesh>
      <TresMesh :position="[0, 1.05, 0]"><TresBoxGeometry :args="[0.3, 0.7, 0.28]" /><TresMeshStandardMaterial color="#1a0f0a" /></TresMesh>
      <TresGroup :position="[0, 0.95, 0]" :rotation="[0, 0, pendulum]"><TresMesh :position="[0, -0.1, 0.15]"><TresCylinderGeometry :args="[0.01, 0.01, 0.5, 6]" /><TresMeshStandardMaterial color="#c9a24a" :metalness="0.8" /></TresMesh><TresMesh :position="[0, -0.36, 0.15]" :rotation="[Math.PI / 2, 0, 0]"><TresCylinderGeometry :args="[0.07, 0.07, 0.02, 14]" /><TresMeshStandardMaterial color="#c9a24a" :metalness="0.8" /></TresMesh></TresGroup>
      <TresMesh :position="[0, 1.65, 0]"><TresBoxGeometry :args="[0.42, 0.5, 0.34]" /><TresMeshStandardMaterial :color="WOOD" :roughness="0.4" /></TresMesh>
      <TresMesh :position="[0, 1.65, 0.18]" :rotation="[Math.PI / 2, 0, 0]"><TresCylinderGeometry :args="[0.17, 0.17, 0.02, 24]" /><TresMeshStandardMaterial color="#efe6cf" emissive="#5a5040" :emissive-intensity="0.3" /></TresMesh>
      <TresGroup :position="[0, 1.65, 0.2]"><TresMesh :rotation="[0, 0, hands.min]" :position="[0, 0, 0]"><TresBoxGeometry :args="[0.012, 0.28, 0.01]" /><TresMeshBasicMaterial color="#111111" /></TresMesh><TresMesh :rotation="[0, 0, hands.hour]"><TresBoxGeometry :args="[0.016, 0.18, 0.01]" /><TresMeshBasicMaterial color="#111111" /></TresMesh></TresGroup>
      <TresMesh :position="[0, 2.0, 0]"><TresBoxGeometry :args="[0.5, 0.08, 0.4]" /><TresMeshStandardMaterial :color="WOOD" /></TresMesh>
    </MansionGlbProp>

    <!-- console tables -->
    <MansionGlbProp v-for="id in ['console-north', 'console-south']" :key="id" :spec="spec(id)">
      <TresMesh :position="[0, 0.76, 0]"><TresBoxGeometry :args="[1.2, 0.05, 0.36]" /><TresMeshStandardMaterial :color="WOOD" :roughness="0.35" /></TresMesh>
      <TresMesh v-for="(x, k) in [-0.55, 0.55]" :key="`l${k}`" :position="[x, 0.37, 0]"><TresBoxGeometry :args="[0.06, 0.74, 0.3]" /><TresMeshStandardMaterial :color="WOOD" /></TresMesh>
      <TresMesh :position="[0.3, 0.9, 0]"><TresCylinderGeometry :args="[0.05, 0.08, 0.24, 12]" /><TresMeshStandardMaterial color="#2f5d8c" :roughness="0.2" /></TresMesh>
      <TresMesh :position="[-0.3, 0.9, 0]"><TresCylinderGeometry :args="[0.015, 0.015, 0.2, 6]" /><TresMeshStandardMaterial color="#efe6cf" /></TresMesh>
      <TresMesh :position="[-0.3, 1.02, 0]" :scale="[1, flameSize(2), 1]"><TresSphereGeometry :args="[0.025, 8, 8]" /><TresMeshBasicMaterial color="#ffd27a" /></TresMesh>
    </MansionGlbProp>

    <!-- portraits in gilt frames -->
    <template v-if="paintings.length">
      <MansionGlbProp v-for="(id, i) in ['portrait-1', 'portrait-2', 'portrait-3']" :key="id" :spec="spec(id)">
        <TresMesh><TresBoxGeometry :args="[0.72, 0.92, 0.05]" /><TresMeshStandardMaterial color="#b88a2e" :metalness="0.6" :roughness="0.35" /></TresMesh>
        <TresMesh :position="[0, 0, 0.03]"><TresPlaneGeometry :args="[0.58, 0.78]" /><TresMeshStandardMaterial :map="paintings[i]" :roughness="0.7" /></TresMesh>
      </MansionGlbProp>
    </template>

    <!-- the storm at each end of the hall -->
    <template v-for="side in [-1, 1]" :key="`win${side}`">
      <TresMesh :position="[side * 6.985, 1.0, 0]" :rotation="[0, -side * Math.PI / 2, 0]">
        <TresPlaneGeometry :args="[1.1, 0.9]" /><TresMeshBasicMaterial :map="rainTex" :color="`rgb(${Math.round(120 + glass * 90)}, ${Math.round(130 + glass * 90)}, ${Math.round(170 + glass * 70)})`" :fog="false" />
      </TresMesh>
      <TresMesh :position="[side * 6.97, 1.0, 0]"><TresBoxGeometry :args="[0.06, 1.0, 0.05]" /><TresMeshStandardMaterial color="#2a190f" /></TresMesh>
      <TresMesh :position="[side * 6.97, 1.0, 0]"><TresBoxGeometry :args="[0.06, 0.04, 1.2]" /><TresMeshStandardMaterial color="#2a190f" /></TresMesh>
      <TresMesh :position="[side * 6.97, 1.5, 0]"><TresBoxGeometry :args="[0.06, 0.06, 1.3]" /><TresMeshStandardMaterial color="#2a190f" /></TresMesh>
      <TresMesh :position="[side * 6.97, 0.52, 0]"><TresBoxGeometry :args="[0.1, 0.06, 1.3]" /><TresMeshStandardMaterial color="#2a190f" /></TresMesh>
    </template>
  </TresGroup>
</template>
