<script setup lang="ts">
import { timeState } from '~/utils/quiz'
// Shows the seconds the page was given by the quiz service (counted down from its last number). Display only.
const props = defineProps<{ seconds: number; total: number }>()
const R = 46
const C = 2 * Math.PI * R
const frac = computed(() => Math.min(1, Math.max(0, props.seconds / Math.max(props.total, 1))))
const state = computed(() => timeState(props.seconds))
</script>
<template>
  <div class="cd" :class="state" role="timer" :aria-label="state === 'up' ? 'Time is up' : `${seconds} seconds left`">
    <svg viewBox="0 0 110 110"><circle cx="55" cy="55" :r="R" class="track" /><circle cx="55" cy="55" :r="R" class="bar" :stroke-dasharray="C" :stroke-dashoffset="C * (1 - frac)" transform="rotate(-90 55 55)" /></svg>
    <div class="t"><strong>{{ seconds }}</strong><small>{{ state === 'up' ? 'TIME UP' : 'sec' }}</small></div>
  </div>
</template>
<style scoped>
.cd { position: relative; width: 112px; height: 112px; --c: var(--accent-2); }
.low { --c: var(--warn); } .critical { --c: var(--danger); animation: shake 0.5s ease-in-out infinite; } .up { --c: var(--danger); }
svg { width: 100%; height: 100%; } .track { fill: #0f0e2b; stroke: #26245e; stroke-width: 8; } .bar { fill: none; stroke: var(--c); stroke-width: 8; stroke-linecap: round; transition: stroke-dashoffset 0.3s linear, stroke 0.3s; filter: drop-shadow(0 0 6px var(--c)); }
.t { position: absolute; inset: 0; display: grid; place-content: center; text-align: center; } .t strong { font-size: 2.3rem; line-height: 1; color: var(--c); } .t small { color: var(--muted); font-size: 0.65rem; letter-spacing: 0.12em; }
@keyframes shake { 25% { transform: translateX(-2px); } 75% { transform: translateX(2px); } }
</style>
