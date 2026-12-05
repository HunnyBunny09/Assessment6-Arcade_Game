<script setup lang="ts">
// Chooses between the explorable 3D scene and a flat 2D plan. The scene is only decoration plus a way to point at things:
// nothing in it can change a game result.
import type { Named } from '~/utils/mystery'
import type { SceneTarget } from '~/utils/mansion'

const props = defineProps<{
  rooms: Named[]; suspects: (Named & { role?: string })[]; searched: string[]
  active: string[]; focus: SceneTarget | null; speaking: string[]; found: string | null; canInteract: boolean
}>()
const emit = defineEmits<{ near: [target: SceneTarget | null]; interact: [target: SceneTarget]; pick: [target: SceneTarget] }>()

const view = useCookie<'3d' | 'flat'>('arcade_view', { default: () => '3d', sameSite: 'lax', maxAge: 60 * 60 * 24 * 365 })
const webgl = ref(false)
const reduced = ref(false)
onMounted(() => {
  try {
    const canvas = document.createElement('canvas')
    webgl.value = !!(canvas.getContext('webgl2') || canvas.getContext('webgl'))
  } catch { webgl.value = false }
  reduced.value = window.matchMedia('(prefers-reduced-motion: reduce)').matches
})
const show3d = computed(() => view.value === '3d' && webgl.value)
const toggle = () => { view.value = view.value === '3d' ? 'flat' : '3d' }
const pick = (target: SceneTarget) => emit('pick', target)
</script>
<template>
  <div class="shell3d">
    <MansionScene v-if="show3d" :rooms="props.rooms" :suspects="props.suspects" :searched="props.searched" :active="props.active"
      :focus="props.focus" :speaking="props.speaking" :found="props.found" :can-interact="props.canInteract" :still="reduced"
      @near="(t) => emit('near', t)" @interact="(t) => emit('interact', t)" />
    <div v-else class="flat" aria-label="Floor plan">
      <p v-if="view === '3d' && !webgl" class="note">3D is not available in this browser, so here is the flat plan.</p>
      <div class="rooms">
        <button v-for="room in props.rooms" :key="room.id" type="button" class="room" :class="{ done: props.searched.includes(room.id), on: props.focus?.id === room.id }"
          @click="pick({ kind: 'room', id: room.id })">
          {{ room.name }}<span v-if="props.searched.includes(room.id)"> ✔</span>
        </button>
      </div>
      <div class="people">
        <button v-for="s in props.suspects" :key="s.id" type="button" class="chip" :class="{ on: props.active.includes(s.id) }"
          @click="pick({ kind: 'suspect', id: s.id })">{{ s.name }}</button>
        <button type="button" class="chip" :class="{ on: props.focus?.kind === 'files' }" @click="pick({ kind: 'files', id: 'files' })">Case files</button>
      </div>
    </div>
    <button class="btn ghost toggle" type="button" :disabled="!webgl && view === 'flat'" @click="toggle">
      {{ show3d ? 'Flat view' : '3D view' }}
    </button>
  </div>
</template>
<style scoped>
.shell3d { position: relative; min-height: 340px; height: 100%; border: 1px solid var(--line); border-radius: var(--radius); overflow: hidden; background: var(--bg-2); }
.toggle { position: absolute; top: 0.6rem; right: 0.6rem; padding: 0.3rem 0.7rem; font-size: 0.85rem; z-index: 3; }
.flat { padding: 2.5rem 1rem 1rem; display: grid; gap: 1rem; }
.note { color: var(--muted); margin: 0; }
.rooms { display: grid; grid-template-columns: 1fr 1fr; gap: 0.6rem; }
.room { font: inherit; background: none; cursor: pointer; border: 1px dashed var(--line); border-radius: var(--radius-sm); padding: 1.2rem 0.8rem; text-align: center; color: var(--muted); }
.room.done { border-style: solid; border-color: var(--accent); color: var(--text); }
.room.on { background: var(--surface-2); color: var(--text); }
.people { display: flex; flex-wrap: wrap; gap: 0.4rem; }
.chip { font: inherit; background: none; cursor: pointer; border: 1px solid var(--line); border-radius: 999px; padding: 0.2rem 0.7rem; font-size: 0.85rem; color: var(--muted); }
.chip.on { border-color: var(--accent); color: var(--text); background: var(--surface-2); }
</style>
