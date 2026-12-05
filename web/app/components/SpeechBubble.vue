<script setup lang="ts">
// A comic speech bubble. `kind` says where the words came from, so the player can always tell scripted lines from real AI output.
const props = defineProps<{ who: string; text: string; kind: 'scripted' | 'ai' | 'service'; x: number; max?: number }>()
const half = computed(() => (props.max ?? 28) / 2)
const at = computed(() => Math.min(100 - half.value - 1, Math.max(half.value + 1, props.x)))
const tail = computed(() => `${Math.min(88, Math.max(12, 50 + ((props.x - at.value) / (props.max ?? 28)) * 100))}%`)
const badge = computed(() => ({ scripted: 'Scripted line', ai: 'AI critic', service: 'From the kitchen' })[props.kind])
</script>
<template>
  <div class="bub" :class="kind" :style="{ left: `${at}%`, width: `${max ?? 28}%`, '--tail': tail }" role="status">
    <p class="who"><strong>{{ who }}</strong><span class="tag">{{ badge }}</span></p>
    <p class="txt">{{ text }}</p>
  </div>
</template>
<style scoped>
.bub { position: absolute; bottom: 61.5%; transform: translateX(-50%); z-index: 7; background: #fffdf6; color: #231a12; border: 0.25cqw solid #1c0f12; border-radius: 1.6cqw; padding: 0.8cqw 1.1cqw; box-shadow: 0 0.5cqw 0 rgba(0, 0, 0, 0.35); animation: pop 0.28s cubic-bezier(0.3, 1.5, 0.5, 1); }
.bub::after { content: ''; position: absolute; top: 100%; left: var(--tail); width: 1.6cqw; height: 1.6cqw; background: #fffdf6; border: 0.25cqw solid #1c0f12; border-top: 0; border-left: 0; transform: translate(-50%, -0.9cqw) rotate(45deg); }
.who { margin: 0 0 0.3cqw; display: flex; gap: 0.6cqw; align-items: center; font-size: 0.95cqw; }
.tag { font-size: 0.7cqw; font-weight: 800; letter-spacing: 0.05em; text-transform: uppercase; padding: 0.1cqw 0.6cqw; border-radius: 99px; background: #e3ddd0; color: #5a4a3a; }
.ai .tag { background: #cfeebd; color: #25601a; } .service .tag { background: #ffd8c4; color: #8a3a12; }
.txt { margin: 0; font-size: 1.15cqw; line-height: 1.32; font-weight: 600; }
@keyframes pop { from { opacity: 0; transform: translateX(-50%) scale(0.7); } to { opacity: 1; transform: translateX(-50%) scale(1); } }
@media (prefers-reduced-motion: reduce) { .bub { animation: none; } }
</style>
