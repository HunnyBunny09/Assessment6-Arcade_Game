<script setup lang="ts">
// The control dock right after judging: the outcome in plain words, the critic's real note, and where to go next.
import { MAX_ATTEMPTS, outcomeText, type KitchenJob } from '~/utils/kitchen'
const props = defineProps<{ job: KitchenJob; shown: boolean }>()
const emit = defineEmits<{ board: []; again: [] }>()
const head = computed(() => (props.job.status === 'served' ? 'Served!' : props.job.status === 'failed' ? 'Kitchen problem' : 'Refused'))
const last = computed(() => props.job.rounds[props.job.rounds.length - 1] ?? null)
</script>
<template>
  <div class="dock" aria-live="polite">
    <section>
      <p class="eyebrow">Final result</p>
      <h2 :class="job.status">{{ shown ? head : 'Judging…' }}</h2>
      <p v-if="shown" class="lead">{{ outcomeText(job) }}</p>
      <p v-if="shown" class="meta">Attempts used: <strong>{{ job.attempts }} of {{ MAX_ATTEMPTS }}</strong></p>
    </section>
    <section>
      <template v-if="shown && job.dish">
        <p class="badge ai">Chef Gordon · AI critic</p>
        <p class="say">“{{ job.dish.comment }}”</p>
        <p v-if="last?.improvement" class="imp"><strong>His note for next time:</strong> {{ last.improvement }}</p>
      </template>
      <template v-else-if="shown"><p class="dim">No dish was served. A dish is only served when the kitchen's own checks pass.</p></template>
      <p v-else class="dim">Chef Gordon is tasting the dish…</p>
    </section>
    <section class="go">
      <button class="btn big" type="button" :disabled="!shown" @click="emit('board')">See recipe and results</button>
      <button class="btn ghost" type="button" :disabled="!shown" @click="emit('again')">Cook again</button>
      <NuxtLink class="btn ghost" to="/games/kitchen/leaderboard">Leaderboard</NuxtLink>
    </section>
  </div>
</template>
<style scoped>
.dock { display: grid; grid-template-columns: 1fr 1.6fr 0.9fr; gap: 1.2rem; height: 100%; min-height: 0; } @media (max-width: 900px) { .dock { grid-template-columns: 1fr; } }
section { min-height: 0; overflow: auto; } .eyebrow { margin: 0; text-transform: uppercase; letter-spacing: 0.2em; font-size: 0.7rem; color: var(--accent); font-weight: 800; }
h2 { margin: 0.1rem 0 0.3rem; font-family: var(--display); font-size: 2.1rem; } h2.served { color: var(--ok); } h2.refused, h2.failed { color: var(--danger); } .lead { margin: 0; color: #ddd; } .meta { margin: 0.4rem 0 0; color: var(--muted); }
.badge { display: inline-block; font-size: 0.66rem; font-weight: 800; letter-spacing: 0.06em; text-transform: uppercase; padding: 0.1rem 0.55rem; border-radius: 999px; margin: 0; } .badge.ai { background: rgba(183, 230, 90, 0.18); color: var(--ok); }
.say { font-family: var(--display); font-style: italic; font-size: 1.2rem; margin: 0.5rem 0; } .imp { margin: 0; color: #ddd; } .dim { color: var(--muted); }
.go { display: flex; flex-direction: column; gap: 0.6rem; justify-content: center; align-items: stretch; } .big { padding: 0.9rem 1.2rem; }
</style>
