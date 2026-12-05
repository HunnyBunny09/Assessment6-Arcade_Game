<script setup lang="ts">
// The control dock for the studio: who you are talking to, how tonight works, and where to go. Horizontal, three columns.
import { CAST, castOf } from '~/utils/cast'
import { MAX_ATTEMPTS, MAX_INGREDIENTS, PASS_SCORE } from '~/utils/kitchen'
import { STATIONS, type StationId } from '~/utils/kitchenmap'
import { TALK } from '~/utils/kitchenscript'
const props = defineProps<{ talking: StationId | null }>()
const emit = defineEmits<{ go: [id: StationId] }>()
const talk = computed(() => (props.talking ? TALK[props.talking] : null))
const who = computed(() => { const c = castOf(props.talking); return c ? CAST[c] : null })
const steps = [
  { n: 1, t: 'Fill the pantry', d: `Pick up to ${MAX_INGREDIENTS} ingredients and name your allergies.` },
  { n: 2, t: 'Inspection', d: 'The Pantry Inspector accepts, rejects or sets aside every item.' },
  { n: 3, t: 'Cooking', d: 'Chef Marco writes a recipe and Dr. Olivia checks the nutrition.' },
  { n: 4, t: 'Judging', d: `Chef Gordon must score it ${PASS_SCORE}/10 or more. ${MAX_ATTEMPTS} attempts in total.` },
]
</script>
<template>
  <div class="dock">
    <section class="who" aria-label="Who you are talking to">
      <template v-if="talk">
        <p class="eyebrow">{{ who ? `${who.colourName} team` : 'The studio' }}</p>
        <h2>{{ talk.title }}</h2>
        <p class="role"><span v-if="who" class="dot" :style="{ background: who.colour }" />{{ talk.role }}</p>
        <p class="purpose">{{ talk.purpose }}</p>
        <p v-if="talk.portrait" class="dim">Scripted lines only. The real AI work happens after you send your pantry.</p>
        <ul v-if="props.talking === 'board'" class="rules"><li>Up to {{ MAX_INGREDIENTS }} ingredients.</li><li>Tell us your allergies.</li><li>Chef Gordon must give {{ PASS_SCORE }}/10 or more.</li><li>{{ MAX_ATTEMPTS }} attempts in total.</li></ul>
      </template>
      <template v-else>
        <p class="eyebrow">Live from the Last Chance Kitchen</p>
        <h2>Welcome, contestant!</h2>
        <p class="purpose">Click anyone on the stage to meet them, or use the arrow keys and Enter. When you are ready, open the fridge.</p>
      </template>
    </section>

    <section class="how" aria-label="How the show works">
      <ol><li v-for="s in steps" :key="s.n"><span class="n">{{ s.n }}</span><div><strong>{{ s.t }}</strong><p>{{ s.d }}</p></div></li></ol>
    </section>

    <section class="go" aria-label="Go to a station">
      <button class="btn big" type="button" @click="emit('go', 'fridge')">Open the fridge</button>
      <div class="chips"><button v-for="s in STATIONS.filter((x) => x.id !== 'fridge')" :key="s.id" type="button" class="st" :class="{ on: talking === s.id }" @click="emit('go', s.id)">{{ s.name }}</button></div>
    </section>
  </div>
</template>
<style scoped>
.dock { display: grid; grid-template-columns: 1.15fr 1.5fr 1fr; gap: 1.2rem; height: 100%; min-height: 0; }
@media (max-width: 900px) { .dock { grid-template-columns: 1fr; } }
section { min-height: 0; overflow: auto; }
.eyebrow { margin: 0; text-transform: uppercase; letter-spacing: 0.2em; font-size: 0.68rem; color: var(--accent); font-weight: 800; }
h2 { margin: 0.15rem 0 0.2rem; font-family: var(--display); font-size: 1.6rem; line-height: 1.1; }
.role { margin: 0; color: var(--muted); font-weight: 700; display: flex; align-items: center; gap: 0.5rem; } .dot { width: 0.8rem; height: 0.8rem; border-radius: 50%; border: 2px solid #000; }
.purpose { margin: 0.5rem 0 0; color: #ddd; } .dim { color: var(--muted); font-size: 0.86rem; margin: 0.4rem 0 0; }
.rules { margin: 0.5rem 0 0; padding-left: 1.1rem; color: #ddd; }
.how ol { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(2, 1fr); gap: 0.6rem; } .how li { display: flex; gap: 0.7rem; background: #262626; border-radius: 14px; padding: 0.6rem 0.8rem; }
.n { flex: none; width: 1.8rem; height: 1.8rem; border-radius: 50%; display: grid; place-items: center; background: var(--accent); color: var(--accent-ink); font-weight: 800; } .how p { margin: 0.1rem 0 0; color: var(--muted); font-size: 0.86rem; line-height: 1.3; }
.go { display: flex; flex-direction: column; gap: 0.7rem; justify-content: center; } .big { padding: 0.9rem 1.4rem; font-size: 1.05rem; }
.chips { display: flex; flex-wrap: wrap; gap: 0.4rem; } .st { font: inherit; font-weight: 600; font-size: 0.85rem; color: var(--text); background: #262626; border: 1px solid #3a3a3a; border-radius: 999px; padding: 0.35rem 0.8rem; cursor: pointer; } .st:hover, .st.on { border-color: var(--accent); background: #3a2518; }
</style>
