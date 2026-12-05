<script setup lang="ts">
// A comic speech bubble. `kind` says where the words came from, so the player can always tell a scripted line from
// the real thing the quiz service sent back.
const props = defineProps<{ who: string; text: string; kind: 'scripted' | 'ai' | 'service'; x: number; bottom: number; width?: number }>()
defineEmits<{ close: [] }>()
const w = computed(() => props.width ?? 27)
const at = computed(() => Math.min(100 - w.value / 2 - 0.8, Math.max(w.value / 2 + 0.8, props.x)))
const tail = computed(() => `${Math.min(90, Math.max(10, 50 + ((props.x - at.value) / w.value) * 100))}%`)
const badge = computed(() => ({ scripted: 'Scripted line', ai: 'AI said', service: 'Studio' })[props.kind])
</script>
<template>
  <div class="bub" :class="kind" :style="{ left: `${at}%`, width: `${w}%`, bottom: `${bottom}%`, '--tail': tail }" role="status">
    <p class="who"><strong>{{ who }}</strong><span class="tag">{{ badge }}</span><button type="button" class="x" aria-label="Close" @click="$emit('close')">×</button></p>
    <p class="txt">{{ text }}</p>
  </div>
</template>
<style scoped>
.bub { position: absolute; transform: translateX(-50%); z-index: 9; background: #fffdf6; color: #1a1030; border: 0.25cqw solid #1a1030; border-radius: 1.5cqw; padding: 0.7cqw 1cqw; box-shadow: 0 0.5cqw 0 rgba(0, 0, 0, 0.4); animation: pop 0.28s cubic-bezier(0.3, 1.5, 0.5, 1); }
.bub::after { content: ''; position: absolute; top: 100%; left: var(--tail); width: 1.5cqw; height: 1.5cqw; background: #fffdf6; border: 0.25cqw solid #1a1030; border-top: 0; border-left: 0; transform: translate(-50%, -0.85cqw) rotate(45deg); }
.who { margin: 0 0 0.25cqw; display: flex; gap: 0.6cqw; align-items: center; font-size: 0.95cqw; }
.tag { font-size: 0.68cqw; font-weight: 800; letter-spacing: 0.05em; text-transform: uppercase; padding: 0.1cqw 0.6cqw; border-radius: 99px; background: #e3ddf0; color: #4a3a7a; }
.ai .tag { background: #c9f2d9; color: #17623a; } .service .tag { background: #ffe1b8; color: #8a4a12; }
.x { margin-left: auto; font: inherit; font-size: 1.3cqw; line-height: 1; border: 0; background: transparent; cursor: pointer; color: #4a3a7a; padding: 0 0.3cqw; }
.txt { margin: 0; font-size: 1.1cqw; line-height: 1.3; font-weight: 600; }
@keyframes pop { from { opacity: 0; transform: translateX(-50%) scale(0.7); } to { opacity: 1; transform: translateX(-50%) scale(1); } }
@media (prefers-reduced-motion: reduce) { .bub { animation: none; } }
</style>
