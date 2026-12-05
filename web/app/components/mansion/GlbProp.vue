<script setup lang="ts">
// Draws the real GLB model if public/models has it, otherwise whatever is in the default slot (the procedural stand-in).
import type { Object3D } from '~/composables/useGlb'
import { modelUrl, type ModelSpec } from '~/utils/models'
import { loadGlb } from '~/composables/useGlb'

const props = defineProps<{ spec: ModelSpec }>()
const model = shallowRef<Object3D | null>(null)
const loaded = ref(false)
onMounted(async () => { model.value = await loadGlb(modelUrl(props.spec)); loaded.value = !!model.value })
</script>
<template>
  <TresGroup :position="spec.at" :rotation="[0, spec.turn, 0]" :scale="[spec.scale, spec.scale, spec.scale]">
    <primitive v-if="model" :object="model" />
    <slot v-else />
  </TresGroup>
</template>
