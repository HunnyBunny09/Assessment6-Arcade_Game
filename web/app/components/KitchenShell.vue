<script setup lang="ts">
// Chooses between the explorable 3D kitchen and a flat list of stations (no WebGL, or the player prefers it).
import type { Crew, KitchenJob } from '~/utils/kitchen'
import { STATIONS, type StationId } from '~/utils/kitchenmap'
defineProps<{
  job: KitchenJob | null; active: Crew | null; plated: boolean; judging: boolean; fridgeOpen: boolean
  focus: { id: StationId; n: number } | null; frame: StationId | null; speaking: StationId | null; canInteract: boolean
}>()
const emit = defineEmits<{ near: [id: StationId | null]; interact: [id: StationId] }>()
const view = useCookie<'3d' | 'flat'>('arcade_view', { default: () => '3d', sameSite: 'lax', maxAge: 60 * 60 * 24 * 365 })
const webgl = ref(false)
const reduced = ref(false)
onMounted(() => {
  try { const c = document.createElement('canvas'); webgl.value = !!(c.getContext('webgl2') || c.getContext('webgl')) } catch { webgl.value = false }
  reduced.value = window.matchMedia('(prefers-reduced-motion: reduce)').matches
})
const show3d = computed(() => view.value === '3d' && webgl.value)
const toggle = () => { view.value = view.value === '3d' ? 'flat' : '3d' }
</script>
<template>
  <div class="shell">
    <KitchenScene v-if="show3d" :job="job" :active="active" :plated="plated" :judging="judging" :fridge-open="fridgeOpen" :focus="focus" :frame="frame"
      :speaking="speaking" :can-interact="canInteract" :still="reduced" @near="(id) => emit('near', id)" @interact="(id) => emit('interact', id)" />
    <div v-else class="flat" aria-label="Kitchen stations">
      <p v-if="view === '3d' && !webgl" class="note">3D is not available in this browser, so here are the stations as a list.</p>
      <ul><li v-for="s in STATIONS" :key="s.id"><button type="button" class="st" :class="{ on: speaking === s.id || frame === s.id }" @click="emit('interact', s.id)">{{ s.name }}</button></li></ul>
    </div>
    <button class="btn ghost toggle" type="button" :disabled="!webgl && view === 'flat'" @click="toggle">{{ show3d ? 'Flat view' : '3D view' }}</button>
  </div>
</template>
<style scoped>
.shell { position: relative; min-height: 360px; height: 100%; border-radius: 22px; overflow: hidden; background: #16110e; box-shadow: var(--shadow); }
.toggle { position: absolute; top: 0.6rem; right: 0.6rem; padding: 0.3rem 0.8rem; font-size: 0.85rem; z-index: 3; }
.flat { padding: 3rem 1rem 1rem; } .note { color: var(--muted); } ul { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(2, 1fr); gap: 0.6rem; }
.st { width: 100%; font: inherit; font-weight: 700; color: var(--text); background: #262626; border: 1px solid #3a3a3a; border-radius: 14px; padding: 1.2rem 0.8rem; cursor: pointer; } .st.on { border-color: var(--accent); background: #3a2518; }
</style>
