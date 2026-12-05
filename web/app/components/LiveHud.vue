<script setup lang="ts">
// The control dock while the kitchen works: what stage we are at, the three attempts, and the live feed. All of it is the service's data.
import { MAX_ATTEMPTS, passed, scoreTone, type KitchenJob } from '~/utils/kitchen'
const props = defineProps<{ job: KitchenJob; stage: 'inspect' | 'cook' | 'judge'; attempt: number; host: string; error: string; lost: boolean }>()
const emit = defineEmits<{ retry: [] }>()
const last = computed(() => props.job.rounds[props.job.rounds.length - 1] ?? null)
const steps = computed(() => [
  { t: 'Inspection', on: props.stage === 'inspect', done: props.stage !== 'inspect' },
  { t: 'Cooking', on: props.stage === 'cook', done: props.stage === 'judge' || props.job.rounds.length > 0 },
  { t: 'Judging', on: props.stage === 'judge', done: false },
])
</script>
<template>
  <div class="dock" aria-live="polite">
    <section>
      <ol class="steps" aria-label="Stages"><li v-for="(s, n) in steps" :key="s.t" :class="{ on: s.on, done: s.done }"><span>{{ n + 1 }}</span>{{ s.t }}</li></ol>
      <p class="host" role="status"><span class="badge">Scripted</span> <strong>Alex:</strong> {{ host }}</p>
      <StatusBanner v-if="error" kind="error" :text="error" />
      <div v-if="lost" class="lost"><StatusBanner kind="info" text="Lost touch with the kitchen. Your dish may still be cooking." /><button class="btn" @click="emit('retry')">Check on the kitchen</button></div>
    </section>

    <section aria-label="Attempts">
      <h3>Attempts</h3>
      <ol class="attempts">
        <li v-for="n in MAX_ATTEMPTS" :key="n" :class="{ now: n === attempt && !job.rounds[n - 1], idle: n > attempt }">
          <span>Attempt {{ n }}<small v-if="job.rounds[n - 1]"> · {{ job.rounds[n - 1]!.title }}</small></span>
          <span v-if="job.rounds[n - 1]?.score != null" class="sc" :class="scoreTone(job.rounds[n - 1]!.score)">{{ job.rounds[n - 1]!.score }}/10</span>
          <span v-else-if="n === attempt" class="sc">{{ stage === 'judge' ? 'being judged' : stage === 'inspect' ? 'waiting' : 'cooking' }}</span>
          <span v-else class="sc dim">–</span>
        </li>
      </ol>
      <div v-if="last && last.score != null && !passed(last.score)" class="redo">
        <p><span class="badge ai">Chef Gordon · AI critic</span> “{{ last.comment }}”</p>
        <p v-if="last.improvement"><strong>To improve:</strong> {{ last.improvement }}</p>
      </div>
    </section>

    <section aria-label="Kitchen feed">
      <h3>Kitchen feed</h3>
      <ul class="feed"><li v-for="(l, n) in job.progress" :key="n">{{ l }}</li></ul>
      <p v-if="stage === 'inspect'" class="dim small">The inspector is sorting your basket onto the trays.</p>
    </section>
  </div>
</template>
<style scoped>
.dock { display: grid; grid-template-columns: 1fr 1.25fr 1fr; gap: 1.2rem; height: 100%; min-height: 0; }
@media (max-width: 900px) { .dock { grid-template-columns: 1fr; } }
section { min-height: 0; overflow: auto; display: grid; gap: 0.6rem; align-content: start; }
h3 { margin: 0; font-size: 0.75rem; letter-spacing: 0.14em; text-transform: uppercase; color: var(--accent); }
.steps { list-style: none; margin: 0; padding: 0; display: flex; gap: 0.4rem; flex-wrap: wrap; } .steps li { display: flex; align-items: center; gap: 0.45rem; padding: 0.3rem 0.8rem 0.3rem 0.35rem; border-radius: 999px; background: #222; color: var(--muted); font-weight: 600; font-size: 0.86rem; }
.steps span { width: 1.4rem; height: 1.4rem; border-radius: 50%; display: grid; place-items: center; background: #333; font-size: 0.75rem; } .steps li.on { background: rgba(255, 120, 61, 0.16); color: var(--text); } .steps li.on span { background: var(--accent); color: var(--accent-ink); animation: pulse 1.4s ease-in-out infinite; } .steps li.done span { background: var(--ok); color: var(--accent-ink); }
.host { margin: 0; padding: 0.6rem 0.9rem; border-radius: 12px; background: #262018; border-left: 4px solid var(--accent); }
.badge { display: inline-block; font-size: 0.64rem; font-weight: 800; letter-spacing: 0.06em; text-transform: uppercase; padding: 0.1rem 0.5rem; border-radius: 999px; margin-right: 0.3rem; background: #3a3a3a; color: #ddd; } .badge.ai { background: rgba(183, 230, 90, 0.18); color: var(--ok); }
.attempts { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.35rem; } .attempts li { display: flex; justify-content: space-between; gap: 1rem; padding: 0.45rem 0.7rem; border-radius: 10px; background: #2a2a2a; } .attempts li.now { background: rgba(255, 120, 61, 0.18); } .attempts li.idle { opacity: 0.45; } .attempts small { color: var(--muted); }
.sc { font-weight: 800; } .sc.bad { color: var(--danger); } .sc.ok { color: var(--warn); } .sc.good { color: var(--ok); } .dim { color: var(--muted); } .small { font-size: 0.85rem; margin: 0; }
.redo { color: var(--warn); } .redo p { margin: 0.25rem 0; font-size: 0.92rem; }
.feed { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.25rem; color: #ccc; font-size: 0.9rem; } .feed li::before { content: '•'; color: var(--accent); margin-right: 0.5rem; } .feed li:last-child { color: var(--text); font-weight: 600; }
.lost { display: flex; gap: 0.8rem; align-items: center; flex-wrap: wrap; }
@keyframes pulse { 50% { opacity: 0.45; transform: scale(0.88); } }
</style>
