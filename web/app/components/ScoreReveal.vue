<script setup lang="ts">
import { PASS_SCORE, scoreTone } from '~/utils/kitchen'
const props = defineProps<{ score: number }>()
const shown = ref(0)
const done = ref(false)
const reduce = import.meta.client && window.matchMedia('(prefers-reduced-motion: reduce)').matches
let timer: ReturnType<typeof setInterval> | undefined
onMounted(() => {
  if (reduce) { shown.value = props.score; done.value = true; return }
  timer = setInterval(() => {
    if (shown.value >= props.score) { clearInterval(timer); done.value = true; return }
    shown.value += 1
  }, 160)
})
onBeforeUnmount(() => clearInterval(timer))
const tone = computed(() => scoreTone(props.score))
</script>
<template>
  <div class="score" :class="[tone, { done }]" role="img" :aria-label="`Critic score ${score} out of 10`">
    <div class="ring"><span class="num">{{ shown }}</span><span class="of">/10</span></div>
    <span class="verdict" :class="{ show: done }">{{ done ? (score >= PASS_SCORE ? 'PASSED' : 'NOT GOOD ENOUGH') : 'Judging…' }}</span>
  </div>
</template>
<style scoped>
.score { display: grid; justify-items: center; gap: 0.6rem; }
.ring { width: 132px; height: 132px; border-radius: 50%; display: grid; place-content: center; text-align: center; background: #181818; border: 6px solid var(--line); box-shadow: 0 0 40px color-mix(in srgb, var(--tone, #888) 35%, transparent); transition: border-color 0.4s; }
.num { font-size: 3rem; font-weight: 800; line-height: 1; } .of { color: var(--muted); font-size: 0.95rem; }
.verdict { font-weight: 800; letter-spacing: 0.1em; font-size: 0.8rem; opacity: 0.5; } .verdict.show { opacity: 1; animation: pop 0.4s ease; }
.bad { --tone: var(--danger); } .ok { --tone: var(--warn); } .good { --tone: var(--ok); }
.done .ring { border-color: var(--tone); } .done .num, .done .verdict { color: var(--tone); }
@keyframes pop { from { transform: scale(1.5); opacity: 0; } to { transform: scale(1); opacity: 1; } }
</style>
