<script setup lang="ts">
// The landscape results board: recipe, how the dish evolved, and the leaderboard, side by side. All real data from the service.
import { MAX_ATTEMPTS, outcomeText, passed, scoreTone, type KitchenJob } from '~/utils/kitchen'
defineProps<{ job: KitchenJob; board: unknown }>()
const emit = defineEmits<{ close: []; again: [] }>()
</script>
<template>
  <div class="board" role="dialog" aria-label="Final results">
    <header>
      <h2 :class="job.status">{{ job.status === 'served' ? 'Served' : job.status === 'failed' ? 'Kitchen problem' : 'Refused' }}</h2>
      <p>{{ outcomeText(job) }} <span class="dim">Attempts used: {{ job.attempts }} of {{ MAX_ATTEMPTS }}.</span></p>
      <span class="grow" />
      <button class="btn ghost" type="button" @click="emit('close')">Back to the judging table</button>
      <button class="btn" type="button" @click="emit('again')">Cook again</button>
    </header>
    <div class="cols">
      <section aria-label="Recipe">
        <RecipeCard v-if="job.dish" :dish="job.dish" />
        <div v-else class="box"><h3>No dish was served</h3><p>{{ outcomeText(job) }}</p><p class="dim">A dish is only served when the kitchen's own checks pass.</p></div>
      </section>
      <section aria-label="How the dish evolved">
        <div v-if="job.rounds.length" class="box"><h3>How the dish evolved</h3>
          <ol class="history"><li v-for="r in job.rounds" :key="r.attempt">
            <div class="hrow"><strong>Attempt {{ r.attempt }}: {{ r.title }}</strong>
              <span v-if="r.score !== null" class="sc" :class="scoreTone(r.score)">{{ r.score }}/10 · {{ passed(r.score) ? 'Pass' : 'Redo' }}</span><span v-else class="sc bad">Refused</span></div>
            <p>{{ r.comment }}</p><p v-if="r.improvement" class="imp"><strong>To improve:</strong> {{ r.improvement }}</p></li></ol></div>
        <div v-if="job.setAside.length || job.rejected.length" class="box"><h3>Pantry notes</h3>
          <ul class="chips"><li v-for="i in job.setAside" :key="'s' + i" class="chip warn">Set aside (allergy): {{ i }}</li><li v-for="i in job.rejected" :key="'r' + i" class="chip bad">Rejected, not food: {{ i }}</li></ul></div>
      </section>
      <section aria-label="Leaderboard"><div class="box"><h3>Fridge Wars leaderboard</h3><LeaderboardTable v-if="board" game="kitchen" :board="(board as any)" /><p v-else class="dim">Loading scores…</p>
        <NuxtLink class="btn ghost" to="/games/kitchen/leaderboard">Full leaderboard</NuxtLink></div></section>
    </div>
  </div>
</template>
<style scoped>
.board { position: absolute; inset: 0; z-index: 20; display: grid; grid-template-rows: auto 1fr; gap: 0.8rem; padding: 1rem 1.2rem; background: rgba(14, 10, 8, 0.97); border-radius: 22px; animation: in 0.3s ease; }
header { display: flex; align-items: center; gap: 0.9rem; flex-wrap: wrap; } header p { margin: 0; color: #ddd; } .grow { flex: 1; } .dim { color: var(--muted); }
h2 { margin: 0; font-family: var(--display); font-size: 2rem; } h2.served { color: var(--ok); } h2.refused, h2.failed { color: var(--danger); }
.cols { display: grid; grid-template-columns: 1.35fr 1.2fr 0.9fr; gap: 1rem; min-height: 0; } @media (max-width: 900px) { .cols { grid-template-columns: 1fr; overflow: auto; } }
section { min-height: 0; overflow: auto; display: grid; gap: 0.8rem; align-content: start; padding-right: 0.2rem; }
.box { background: #262626; border-radius: 16px; padding: 0.9rem 1rem; } h3 { margin: 0 0 0.6rem; font-size: 0.75rem; letter-spacing: 0.14em; text-transform: uppercase; color: var(--accent); }
.history { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.8rem; } .history p { margin: 0.2rem 0 0; color: var(--muted); } .history .imp { color: #ddd; } .hrow { display: flex; justify-content: space-between; gap: 1rem; flex-wrap: wrap; }
.sc { font-weight: 800; } .sc.bad { color: var(--danger); } .sc.ok { color: var(--warn); } .sc.good { color: var(--ok); }
.chips { list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 0.4rem; } .chip { border: 1px solid #444; border-radius: 999px; padding: 0.25rem 0.7rem; font-weight: 600; font-size: 0.86rem; } .chip.warn { background: rgba(255, 193, 90, 0.14); border-color: var(--warn); color: var(--warn); } .chip.bad { background: rgba(255, 107, 90, 0.14); border-color: var(--danger); color: var(--danger); }
@keyframes in { from { opacity: 0; transform: scale(0.97); } to { opacity: 1; transform: none; } }
@media (prefers-reduced-motion: reduce) { .board { animation: none; } }
</style>
