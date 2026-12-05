<script setup lang="ts">
import { CAST, castMoods, castOf, type CastId } from '~/utils/cast'
import { MAX_ATTEMPTS, activeCrew, inspectionDone, outcomeText, passed } from '~/utils/kitchen'
import { sceneFor, type StationId } from '~/utils/kitchenmap'
import { TALK, liveLine, lineFor, pantryLine } from '~/utils/kitchenscript'
definePageMeta({ layout: 'game' })
useHead({ title: 'Fridge Wars · PlayHaven Arcade', bodyAttrs: { class: 'theme-kitchen show-kitchen' } })

const k = useKitchen()
const { phase, job } = k
const pantry = usePantry()
const sfx = useSfx()
onMounted(() => { void k.open() })

// ---- the studio: who the player is talking to (scripted lines, labelled as such) ----
const talking = ref<StationId | null>(null)
const visits = reactive<Record<string, number>>({})
const line = computed(() => (talking.value ? lineFor(talking.value, (visits[talking.value] ?? 1) - 1, { ingredients: pantry.ingredients.value.length, allergies: pantry.allergies.value.length }) : ''))
function interact(id: StationId) {
  if (phase.value !== 'intro') return
  sfx.pop()
  if (id === 'fridge') { talking.value = null; k.begin(); return }
  talking.value = id
  visits[id] = (visits[id] ?? 0) + 1
}
function addFromFridge(name: string) { if (pantry.add(name)) sfx.add() }
async function submit() { await k.submit(pantry.ingredients.value, pantry.allergies.value, pantry.servings.value) }

// ---- the live stages, all read from the service's own order ----
const active = computed(() => (job.value ? activeCrew(job.value) : null))
const stage = computed<'inspect' | 'cook' | 'judge'>(() => {
  const j = job.value
  if (!j || !inspectionDone(j)) return 'inspect'
  return active.value === 'critic' ? 'judge' : 'cook'
})
const attempt = computed(() => Math.min(Math.max(job.value?.attempts ?? 1, 1), MAX_ATTEMPTS))
const scene = computed(() => sceneFor(phase.value, stage.value))
const host = computed(() => {
  const j = job.value
  if (!j) return 'Sending your pantry to the kitchen.'
  if (stage.value === 'inspect') return 'The inspector is going through your basket.'
  if (stage.value === 'judge') return 'Chef Gordon is tasting. Nobody breathe.'
  if (j.attempts > 1) return `The critic's notes are back in the kitchen. Attempt ${j.attempts} of ${MAX_ATTEMPTS}.`
  return 'Chef Marco is at the stove with your ingredients.'
})

// ---- results: the dish first, then the score, then the full board ----
const scoreShown = ref(false)
const showBoard = ref(false)
const { board, load: loadBoard } = useLeaderboard('kitchen')
watch(phase, (p, was) => {
  if (p === 'cooking' && was !== 'cooking') sfx.add()
  if (p !== 'results') { scoreShown.value = false; showBoard.value = false; return }
  void loadBoard()
  const reveal = () => { scoreShown.value = true; if (job.value?.dish && passed(job.value.dish.score)) sfx.good(); else sfx.bad() }
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) reveal()
  else setTimeout(reveal, 1800)
}, { immediate: true })
function again() { k.reset(); scoreShown.value = false; showBoard.value = false; talking.value = null }
onMounted(() => { const esc = (e: KeyboardEvent) => { if (e.key === 'Escape') showBoard.value = false }; window.addEventListener('keydown', esc); onBeforeUnmount(() => window.removeEventListener('keydown', esc)) })

// ---- what the stage shows ----
const moods = computed(() => castMoods({ phase: phase.value, stage: stage.value, speaking: phase.value === 'intro' ? castOf(talking.value) : null, basket: pantry.ingredients.value.length, job: job.value, scoreShown: scoreShown.value }))
const spotlight = computed<CastId | null>(() => {
  if (phase.value === 'intro') return castOf(talking.value)
  if (phase.value === 'pantry') return 'inspector'
  if (phase.value === 'results') return 'critic'
  return stage.value === 'inspect' ? 'inspector' : stage.value === 'judge' ? 'critic' : 'chef'
})
type Bubble = { at: CastId; who: string; text: string; kind: 'scripted' | 'ai' | 'service' }
const bubble = computed<Bubble | null>(() => {
  const j = job.value
  if (phase.value === 'intro') { const c = castOf(talking.value); return c && talking.value ? { at: c, who: TALK[talking.value].title, text: line.value, kind: 'scripted' } : null }
  if (phase.value === 'pantry') return { at: 'inspector', who: CAST.inspector.name, text: pantryLine(pantry.ingredients.value.length), kind: 'scripted' }
  if (phase.value === 'cooking' && j) {
    const last = j.rounds[j.rounds.length - 1]
    if (stage.value === 'cook' && last && last.score !== null && !passed(last.score) && last.comment) return { at: 'critic', who: CAST.critic.name, text: last.comment, kind: 'ai' }
    const l = liveLine(stage.value, attempt.value, j.usable.length)
    return { at: l.at, who: CAST[l.at].name, text: l.text, kind: 'scripted' }
  }
  if (phase.value === 'results' && j) {
    if (!scoreShown.value) return { at: 'critic', who: CAST.critic.name, text: 'Hmm. Let us see what we have here.', kind: 'scripted' }
    if (j.dish) return { at: 'critic', who: CAST.critic.name, text: j.dish.comment, kind: 'ai' }
    return { at: 'chef', who: 'The kitchen', text: outcomeText(j), kind: 'service' }
  }
  return null
})
const screenText = computed(() => {
  const j = job.value
  if (phase.value === 'results' && j) return !scoreShown.value ? 'TASTING…' : j.status === 'failed' ? 'KITCHEN PROBLEM' : 'NO DISH SERVED'
  return `ATTEMPT ${attempt.value}: JUDGING`
})
</script>
<template>
  <section class="fw">
    <div class="screen">
      <KitchenStage class="stagebox" :scene="scene" :moods="moods" :interactive="phase === 'intro'" :speaking="talking" :bubble="bubble" :spotlight="spotlight"
        :busy="phase === 'cooking' && stage === 'cook'" :scanning="phase === 'cooking' && stage === 'inspect'" :usable="job?.usable ?? []" :rejected="job?.rejected ?? []" :set-aside="job?.setAside ?? []"
        :plated="phase === 'results' && !!job?.dish" @interact="interact">
        <template #fridge><PantryFridge :basket="pantry.ingredients.value" @add="addFromFridge" /></template>
        <template #display>
          <ScoreReveal v-if="phase === 'results' && scoreShown && job?.dish" :score="job.dish.score" />
          <p v-else class="neon" :class="{ bad: phase === 'results' && scoreShown }">{{ screenText }}</p>
        </template>
        <nav class="corner" aria-label="Game controls">
          <NuxtLink class="pill" to="/">← Games</NuxtLink><span class="grow" />
          <button class="pill" type="button" :aria-pressed="!sfx.muted.value" @click="sfx.toggle()">{{ sfx.muted.value ? 'Sound off' : 'Sound on' }}</button>
          <NuxtLink class="pill" to="/games/kitchen/leaderboard">Leaderboard</NuxtLink>
        </nav>
      </KitchenStage>

      <div class="hud">
        <IntroHud v-if="phase === 'intro'" :talking="talking" @go="interact" />
        <PantryPanel v-else-if="phase === 'pantry'" :busy="k.busy.value" :error="k.error.value" @submit="submit" @back="k.explore()" @sound="(s) => (s === 'add' ? sfx.add() : sfx.pop())" />
        <LiveHud v-else-if="phase === 'cooking' && job" :job="job" :stage="stage" :attempt="attempt" :host="host" :error="k.error.value" :lost="k.lostContact.value" @retry="k.retryPoll" />
        <p v-else-if="phase === 'cooking'" class="wait" role="status">Sending your pantry to the kitchen…</p>
        <ResultsDock v-else-if="phase === 'results' && job" :job="job" :shown="scoreShown" @board="showBoard = true" @again="again" />
      </div>

      <ResultsBoard v-if="showBoard && job" :job="job" :board="board" @close="showBoard = false" @again="again" />
    </div>
  </section>
</template>
<style scoped>
.fw { width: 100%; }
.screen { position: relative; width: min(100%, calc((100dvh - 4.4rem) * 16 / 9)); margin: 0 auto; aspect-ratio: 16 / 9; display: grid; grid-template-rows: auto 1fr; gap: 0.7rem; }
.stagebox { align-self: start; }
.hud { min-height: 0; overflow: hidden; background: var(--surface); border-radius: 18px; padding: 0.9rem 1.2rem; box-shadow: var(--shadow); }
.wait { margin: 0; color: var(--muted); }
.corner { position: absolute; left: 1.2cqw; right: 1.2cqw; top: 1cqw; z-index: 9; display: flex; gap: 0.6cqw; align-items: center; } .grow { flex: 1; }
.pill { font: inherit; font-weight: 800; font-size: 1cqw; color: #231a12; text-decoration: none; background: #fffdf6; border: 0.2cqw solid #1c0f12; border-radius: 99px; padding: 0.35cqw 1.1cqw; cursor: pointer; box-shadow: 0 0.3cqw 0 rgba(0, 0, 0, 0.35); } .pill:hover { background: #ffe9a8; }
.neon { margin: 0; font-weight: 900; letter-spacing: 0.18em; font-size: 2.2cqw; color: #ffd36a; text-shadow: 0 0 1.4cqw rgba(255, 211, 106, 0.7); animation: blink 1.6s ease-in-out infinite; text-align: center; } .neon.bad { color: #ff8a7a; text-shadow: 0 0 1.4cqw rgba(255, 107, 90, 0.6); animation: none; }
@keyframes blink { 50% { opacity: 0.55; } }
@media (max-width: 900px), (max-aspect-ratio: 4 / 3) { .screen { width: 100%; aspect-ratio: auto; grid-template-rows: auto auto; } .hud { overflow: visible; } }
@media (prefers-reduced-motion: reduce) { .neon { animation: none; } }
</style>
