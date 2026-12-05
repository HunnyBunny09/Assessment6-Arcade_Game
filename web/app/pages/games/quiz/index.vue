<script setup lang="ts">
import { CONTESTANTS, LETTERS, NAMES, TOPIC_IDEAS, cleanTopic, gains, pointsOf, topicProblem, winners as winnersOf, type Player } from '~/utils/quiz'
import { QCAST, qMoods, type QCastId, type QView } from '~/utils/qcast'
import { TALK, hostCue, lineFor, type Phase } from '~/utils/quizscript'
import { themeFor, type SpotId } from '~/utils/studiomap'
definePageMeta({ layout: 'game' })
useHead({ title: 'Quiz Showdown · PlayHaven Arcade', bodyAttrs: { class: 'theme-quiz show-quiz' } })

const q = useQuiz()
const { game, busy, picked, seconds, total } = q
const sfx = useSfx()
const step = ref<'intro' | 'setup'>('intro')
const topic = ref('')
const touched = ref(false)
const showFinal = ref(false)
const confirmLeave = ref(false)
const compact = ref(false)
const { board, load: loadBoard } = useLeaderboard('quiz')

onMounted(async () => {
  const mq = window.matchMedia('(max-width: 900px), (max-aspect-ratio: 4 / 3)')
  const sync = () => { compact.value = mq.matches }
  sync(); mq.addEventListener('change', sync); onBeforeUnmount(() => mq.removeEventListener('change', sync))
  if (await q.open() && game.value?.finished) showFinal.value = true
})

const topicError = computed(() => (touched.value ? topicProblem(topic.value) : ''))
const canStart = computed(() => !topicProblem(topic.value) && !busy.value)
async function start() { touched.value = true; if (!canStart.value) return; showFinal.value = false; sfx.pop(); await q.start(cleanTopic(topic.value)) }

// ---- what the service's game state calls for ----
const view = computed<QView>(() => {
  const g = game.value
  if (!g) return busy.value === 'starting' ? 'loading' : step.value === 'setup' ? 'setup' : 'intro'
  if (busy.value === 'next') return 'loading'
  if (g.open) return busy.value === 'answering' ? 'locking' : 'question'
  if (g.finished && showFinal.value) return 'final'
  return g.results.length ? 'result' : 'loading'
})
const last = computed(() => game.value?.results[game.value.results.length - 1] ?? null)
const gain = computed(() => (game.value && q.before.value ? gains(q.before.value, game.value.scoreboard) : null))
const done = computed(() => winnersOf(game.value?.scoreboard ?? []))
const roundShown = computed(() => { const g = game.value; if (!g) return 1; if (busy.value === 'next') return g.round + 1; return view.value === 'result' ? (last.value?.round ?? g.round) : g.round })
const theme = computed(() => themeFor(roundShown.value, game.value?.rounds ?? 5))
const timeUp = computed(() => view.value === 'question' && (seconds.value ?? 1) <= 0)

// ---- studying the question (free, no points) ----
const pins = ref<number[]>([]); const strikes = ref<number[]>([]); const zoom = ref(false); const highlighter = ref(false); const marked = ref<number[]>([])
const toggle = (arr: number[], n: number) => (arr.includes(n) ? arr.filter((x) => x !== n) : [...arr, n])
const pinned = computed(() => pins.value.map((n) => ({ n, text: game.value?.question?.options[n] ?? '' })))
function clearStudy() { pins.value = []; strikes.value = []; marked.value = []; zoom.value = false; highlighter.value = false }
function choose(n: number) { if (view.value === 'question') { picked.value = n; sfx.pop() } }
async function lock() { if (picked.value === null || view.value !== 'question') return; sfx.lock(); await q.lock() }

// ---- the reveal after a round: contestants one at a time (display pacing only; the service already answered) ----
const revealed = ref(3)
let timers: ReturnType<typeof setTimeout>[] = []
const stopTimers = () => { timers.forEach(clearTimeout); timers = [] }
const reduced = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches
function runReveal() {
  stopTimers()
  if (reduced()) { revealed.value = 3; return }
  revealed.value = 0
  for (let i = 1; i <= 3; i++) timers.push(setTimeout(() => { revealed.value = i; sfx.pop() }, 900 * i))
}
onBeforeUnmount(stopTimers)

// ---- stage talk: scripted lines (labelled) and cues ----
const spoken = ref<SpotId | null>(null)
const visits = reactive<Record<string, number>>({})
const cue = ref('')
const dismissed = ref('')
let spokenT: ReturnType<typeof setTimeout> | undefined
let cueT: ReturnType<typeof setTimeout> | undefined
function say(text: string, ms = 6500) { cue.value = text; clearTimeout(cueT); cueT = setTimeout(() => { cue.value = '' }, ms) }
const phase = computed<Phase>(() => (view.value === 'question' || view.value === 'locking' ? 'question' : view.value === 'result' || view.value === 'final' ? 'after' : 'before'))
function spot(id: SpotId) {
  if (id === 'board') { zoom.value = !zoom.value; return }
  if (id === 'scoreboard') return
  visits[id] = (visits[id] ?? 0) + 1; spoken.value = id; dismissed.value = ''; sfx.pop()
  clearTimeout(spokenT); spokenT = setTimeout(() => { spoken.value = null }, 9000)
}
const char = (id: SpotId | null): QCastId | null => (id === 'host' || id === 'rookie' || id === 'professor' || id === 'joker' ? id : null)

watch(() => [game.value?.id, game.value?.round, game.value?.open] as const, ([id, round, open], [pid, pround, popen]) => {
  if (!id || !open || !game.value) return
  if (id === pid && round === pround && popen) return
  clearStudy(); spoken.value = null; picked.value = null
  banner.value = theme.value.name; setTimeout(() => { banner.value = null }, 2200)
  say(hostCue('question', game.value.round, game.value.rounds))
})
const banner = ref<string | null>(null)
watch(() => busy.value, (b) => { if (b === 'answering') { say(hostCue('locked'), 20000); spoken.value = null } else if (b === 'next') say(hostCue('next'), 20000) })
watch(timeUp, (u) => { if (u) { say(hostCue('timeup'), 5000); sfx.bad() } })
watch(seconds, (s) => { if (view.value === 'question' && s !== null && s > 0 && s <= 5) sfx.tick() })
watch(() => game.value?.results.length, (n, was) => {
  if (!n || n === was || view.value !== 'result') return
  cue.value = ''; spoken.value = null; runReveal()
  const r = last.value
  if (r && r.status === 'scored') { if (r.picks.you === r.rightOption) sfx.good(); else sfx.bad() }
})
watch(view, (v) => { if (v === 'final') { void loadBoard(); sfx.good() } })
function seeFinal() { showFinal.value = true; void loadBoard() }
function replay() { q.leave(); stopTimers(); clearStudy(); showFinal.value = false; step.value = 'setup'; touched.value = false; spoken.value = null; cue.value = '' }
async function leaveNow() { q.leave(); confirmLeave.value = false; await navigateTo('/') }

const moods = computed(() => qMoods({ view: view.value, seconds: seconds.value, last: view.value === 'result' ? last.value : null, revealed: revealed.value, board: game.value?.scoreboard ?? [], speaking: char(spoken.value) }))

type Bubble = { at: QCastId; who: string; text: string; kind: 'scripted' | 'ai' | 'service' }
const bubble = computed<Bubble | null>(() => {
  const g = game.value
  let b: Bubble | null = null
  const s = spoken.value
  if (s && s !== 'board' && s !== 'scoreboard') {
    const c = s as QCastId
    if (view.value === 'result' && last.value && c !== 'host' && revealed.value >= 3 && last.value.reasons[c]) b = { at: c, who: QCAST[c].name, text: last.value.reasons[c]!, kind: 'ai' }
    else if (view.value === 'result' && last.value?.host && c === 'host' && revealed.value >= 3) b = { at: 'host', who: QCAST.host.name, text: last.value.host, kind: 'ai' }
    else b = { at: c, who: TALK[s].title, text: lineFor(s, phase.value, (visits[s] ?? 1) - 1), kind: 'scripted' }
  } else if (cue.value) b = { at: 'host', who: QCAST.host.name, text: cue.value, kind: 'scripted' }
  else if (view.value === 'intro' || view.value === 'setup') b = { at: 'host', who: QCAST.host.name, text: step.value === 'setup' ? 'Pick a topic and the studio will do the rest.' : TALK.host.lines.before[0]!, kind: 'scripted' }
  else if (view.value === 'result' && last.value && g) {
    const r = last.value; const i = revealed.value
    if (r.status !== 'scored') b = { at: 'host', who: 'The studio', text: r.status === 'skipped' ? 'The panel could not answer this round, so it was skipped.' : 'The fact checker disagreed with the question, so no points this round.', kind: 'service' }
    else if (i >= 1 && i <= 3) { const c = CONTESTANTS[i - 1]!; if (r.reasons[c]) b = { at: c, who: QCAST[c].name, text: r.reasons[c]!, kind: 'ai' } }
    else if (i >= 3 && r.host) b = { at: 'host', who: QCAST.host.name, text: r.host, kind: 'ai' }
  }
  return b && b.text && b.text !== dismissed.value ? b : null
})
const youPick = computed(() => (last.value && last.value.picks.you !== undefined && last.value.picks.you !== null ? last.value.picks.you : null))
const youRight = computed(() => !!last.value && last.value.status === 'scored' && youPick.value === last.value.rightOption)
</script>
<template>
  <section class="qs">
    <div class="screen">
      <QuizSet :theme="theme" :moods="moods" :view="view" :topic="game?.topic ?? ''" :round="roundShown" :rounds="game?.rounds ?? 5"
        :question="game?.open ? game.question : null" :last="view === 'result' ? last : null" :seconds="seconds" :total="total" :picked="picked" :locked="view === 'locking'"
        :scoreboard="game?.scoreboard ?? []" :gain="view === 'result' ? gain : null" :results="game?.results ?? []" :revealed="revealed" :bubble="bubble" :speaking="spoken"
        :pins="pins" :strikes="strikes" :zoom="zoom" :highlighter="highlighter" :marked="marked" :compact="compact" :banner="banner" :winners="done"
        @pick="choose" @spot="spot" @pin="pins = toggle(pins, $event)" @strike="strikes = toggle(strikes, $event)" @word="marked = toggle(marked, $event)" @close-bubble="dismissed = bubble?.text ?? ''">
        <nav class="corner" aria-label="Game controls">
          <NuxtLink class="pill" to="/">← Games</NuxtLink><span class="grow" />
          <template v-if="game && !confirmLeave"><button class="pill" type="button" @click="confirmLeave = true">Leave game</button></template>
          <span v-else-if="game" class="pill leave" role="alertdialog" aria-label="Leave the game">Leave now? An unfinished game does not count. <button type="button" @click="leaveNow">Yes, leave</button> <button type="button" @click="confirmLeave = false">Stay</button></span>
          <button class="pill" type="button" :aria-pressed="!sfx.muted.value" @click="sfx.toggle()">{{ sfx.muted.value ? 'Sound off' : 'Sound on' }}</button>
          <NuxtLink class="pill" to="/games/quiz/leaderboard">Leaderboard</NuxtLink>
        </nav>
      </QuizSet>

      <div class="hud" aria-live="polite">
        <StatusBanner v-if="q.error.value" kind="error" :text="q.error.value" />

        <!-- intro: meet the show -->
        <div v-if="view === 'intro'" class="dock three">
          <section><p class="eyebrow">Tonight's show</p><h2>Welcome to Quiz Showdown</h2><p class="dim">Click the host or any contestant on the stage to meet them. Press Start quiz when you are ready.</p></section>
          <section><ol class="rules"><li>The studio writes a four-option question on your topic.</li><li>Drag your token to a podium (or press A to D), then lock it in.</li><li>The studio clock decides when time is up.</li><li>The panel answers too. Their picks and reasons appear after each round.</li></ol></section>
          <section class="go"><button class="btn big" type="button" @click="step = 'setup'; sfx.pop()">Start quiz</button><NuxtLink class="btn ghost" to="/games/quiz/leaderboard">Leaderboard</NuxtLink></section>
        </div>

        <!-- setup: choose the topic -->
        <form v-else-if="view === 'setup'" class="dock three" novalidate @submit.prevent="start">
          <section><p class="eyebrow">Get ready</p><div class="field"><label for="topic">Quiz topic</label>
            <input id="topic" v-model="topic" maxlength="40" autocomplete="off" placeholder="e.g. Space, World history, Movies" @blur="touched = true">
            <span v-if="topicError" class="err" role="alert">{{ topicError }}</span><span v-else class="dim">2 to 40 letters, numbers, spaces, &amp; ' or -.</span></div></section>
          <section><p class="eyebrow">Need ideas?</p><div class="ideas"><button v-for="t in TOPIC_IDEAS" :key="t" type="button" class="chip" @click="topic = t; touched = true">{{ t }}</button></div></section>
          <section class="go"><button class="btn big" type="submit" :disabled="!canStart">Start quiz</button><button class="btn ghost" type="button" @click="step = 'intro'">← Back</button></section>
        </form>

        <p v-else-if="view === 'loading'" class="wait" role="status"><span class="spin" />{{ busy === 'starting' ? 'Preparing round 1…' : busy === 'next' ? 'Writing the next question…' : 'Getting the studio ready…' }}</p>

        <!-- a round is open -->
        <div v-else-if="(view === 'question' || view === 'locking') && game" class="dock three">
          <section>
            <p class="eyebrow">{{ theme.name }} · round {{ game.round }} of {{ game.rounds }}</p>
            <p class="dim">{{ theme.tagline }}</p>
            <div class="tools" role="group" aria-label="Study tools (free, no points)">
              <button type="button" class="chip" :aria-pressed="zoom" @click="zoom = !zoom">Zoom</button>
              <button type="button" class="chip" :aria-pressed="highlighter" @click="highlighter = !highlighter">Highlight words</button>
              <button type="button" class="chip" @click="clearStudy">Clear marks</button>
            </div>
            <p v-if="compact" class="cq">{{ game.question?.question }}</p>
            <div v-if="compact" class="opts" role="radiogroup" aria-label="Answer options">
              <button v-for="(o, n) in game.question?.options" :key="n" type="button" class="opt" role="radio" :aria-checked="picked === n" :class="{ sel: picked === n }" :disabled="view === 'locking'" @click="choose(n)"><b>{{ LETTERS[n] }}</b> {{ o }}</button>
            </div>
          </section>
          <section>
            <p class="eyebrow">Compare your pins</p>
            <ul v-if="pinned.length >= 2" class="cmp"><li v-for="p in pinned" :key="p.n"><b>{{ LETTERS[p.n] }}</b> {{ p.text }}</li></ul>
            <p v-else class="dim">Pin two or more podiums to see them side by side. Rule out the ones you do not trust. Studying is free and never scores points.</p>
          </section>
          <section class="go">
            <button class="btn big" type="button" :disabled="picked === null || view === 'locking'" @click="lock">{{ view === 'locking' ? 'Locked in' : picked === null ? 'Choose an answer' : `Lock answer ${LETTERS[picked]}` }}</button>
            <p class="dim" role="status">{{ view === 'locking' ? 'The panel is answering. This can take a few seconds.' : timeUp ? 'The clock is at zero. The studio is closing the round.' : picked === null ? 'You can change your mind until you lock.' : 'Press Enter or the button to lock.' }}</p>
          </section>
        </div>

        <!-- round result -->
        <div v-else-if="view === 'result' && last && game" class="dock three">
          <section>
            <p class="eyebrow">Round {{ last.round }} result</p>
            <h2 :class="youRight ? 'good' : 'bad'">{{ last.status !== 'scored' ? 'No points this round' : youPick === null ? 'No answer from you' : youRight ? 'You got it!' : 'Not this time' }}</h2>
            <p class="dim">You picked <strong>{{ youPick === null ? 'nothing' : LETTERS[youPick] }}</strong><template v-if="last.rightOption !== null && last.status === 'scored'">. The right answer was <strong>{{ LETTERS[last.rightOption] }}</strong>.</template></p>
            <p v-if="gain && gain.you" class="plus">+{{ gain.you }} points</p>
          </section>
          <section>
            <ul class="panel"><li v-for="(c, i) in CONTESTANTS" :key="c" :class="{ held: revealed <= i }"><b>{{ NAMES[c] }}</b>
              <template v-if="revealed > i"> picked <strong>{{ last.picks[c] === null || last.picks[c] === undefined ? 'nothing' : LETTERS[last.picks[c]!] }}</strong><span v-if="last.reasons[c]" class="why"> “{{ last.reasons[c] }}” <i>AI</i></span></template><template v-else> is about to reveal…</template></li></ul>
          </section>
          <section class="go">
            <button v-if="game.finished" class="btn big" type="button" :disabled="revealed < 3" @click="seeFinal">See final results</button>
            <button v-else class="btn big" type="button" :disabled="busy === 'next' || revealed < 3" @click="q.next()">Next round</button>
            <p class="dim">{{ game.finished ? 'That was the last round.' : `Next up: round ${game.round + 1} of ${game.rounds}.` }}</p>
          </section>
        </div>

        <!-- final -->
        <div v-else-if="view === 'final' && game" class="dock three">
          <section><p class="eyebrow">Final standings</p><QuizScoreboard :board="game.scoreboard" :winners="done" /><p class="dim">{{ game.results.length }} of {{ game.rounds }} rounds completed.</p></section>
          <section><p class="eyebrow">Quiz Showdown leaderboard</p><LeaderboardTable v-if="board" game="quiz" :board="board" /><p v-else class="dim">Loading scores…</p></section>
          <section class="go"><button class="btn big" type="button" @click="replay">Play again</button><NuxtLink class="btn ghost" to="/games/quiz/leaderboard">Full leaderboard</NuxtLink><NuxtLink class="btn ghost" to="/" @click="q.leave()">Back to Games</NuxtLink></section>
        </div>
      </div>
    </div>
  </section>
</template>
<style scoped>
.qs { width: 100%; }
.screen { position: relative; width: min(100%, calc((100dvh - 4.4rem) * 16 / 9)); margin: 0 auto; aspect-ratio: 16 / 9; display: grid; grid-template-rows: auto 1fr; gap: 0.7rem; }
.hud { min-height: 0; overflow: auto; background: var(--surface); border-radius: 18px; padding: 0.8rem 1.2rem; box-shadow: var(--shadow); }
.dock { display: grid; gap: 1.2rem; height: 100%; min-height: 0; } .dock.three { grid-template-columns: 1.2fr 1.4fr 0.8fr; }
section { min-height: 0; } .eyebrow { margin: 0 0 0.25rem; text-transform: uppercase; letter-spacing: 0.18em; font-size: 0.7rem; font-weight: 800; color: var(--accent-2); }
h2 { margin: 0 0 0.3rem; font-size: 1.5rem; } h2.good { color: var(--ok); } h2.bad { color: var(--danger); } .dim { color: var(--muted); margin: 0.2rem 0; } .err { color: var(--danger); font-size: 0.9rem; }
.rules { margin: 0; padding-left: 1.2rem; display: grid; gap: 0.3rem; color: #ddd; font-size: 0.92rem; }
.go { display: flex; flex-direction: column; gap: 0.5rem; justify-content: center; align-items: stretch; } .big { padding: 0.85rem 1.2rem; }
.ideas, .tools { display: flex; flex-wrap: wrap; gap: 0.45rem; margin: 0.3rem 0; }
.chip { font: inherit; font-weight: 700; font-size: 0.85rem; background: #23216a; color: var(--text); border: 1px solid #3a3880; border-radius: 999px; padding: 0.3rem 0.85rem; cursor: pointer; } .chip:hover, .chip[aria-pressed='true'] { border-color: var(--accent-2); background: #2d2a8a; }
.wait { display: flex; gap: 0.8rem; align-items: center; margin: 0; color: var(--muted); font-size: 1.1rem; } .spin { width: 26px; height: 26px; border-radius: 50%; border: 4px solid #2a2870; border-top-color: var(--accent-2); animation: rot 0.9s linear infinite; }
.cq { margin: 0.5rem 0 0; font-weight: 800; font-size: 1.15rem; }
.opts { display: grid; gap: 0.4rem; margin-top: 0.5rem; } .opt { font: inherit; color: var(--text); text-align: left; padding: 0.6rem 0.8rem; border-radius: 12px; background: #1d1c52; border: 2px solid #34327a; cursor: pointer; } .opt.sel { border-color: var(--accent-3); background: #2d2a6e; } .opt:disabled { opacity: 0.7; }
.cmp { list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(auto-fit, minmax(10rem, 1fr)); gap: 0.5rem; } .cmp li { background: #1d1c52; border: 1px solid #3a3880; border-radius: 12px; padding: 0.5rem 0.7rem; }
.plus { margin: 0.2rem 0 0; color: var(--ok); font-weight: 900; font-size: 1.3rem; }
.panel { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.5rem; } .panel li.held { opacity: 0.55; } .why { color: #ddd; font-style: italic; } .why i { font-style: normal; font-size: 0.65rem; font-weight: 800; background: rgba(77, 255, 176, 0.18); color: var(--ok); border-radius: 99px; padding: 0.05rem 0.45rem; margin-left: 0.3rem; }
.corner { position: absolute; left: 1.2cqw; right: 1.2cqw; bottom: 1.2cqw; z-index: 12; display: flex; gap: 0.6cqw; align-items: center; justify-content: flex-start; pointer-events: none; } .corner > * { pointer-events: auto; } .grow { flex: 1; }
.pill { font: inherit; font-weight: 800; font-size: 0.95cqw; color: #1a1030; text-decoration: none; background: #fffdf6; border: 0.2cqw solid #1a1030; border-radius: 99px; padding: 0.3cqw 1cqw; cursor: pointer; box-shadow: 0 0.3cqw 0 rgba(0, 0, 0, 0.35); } .pill:hover { background: #ffe9a8; }
.pill.leave button { font: inherit; font-weight: 800; margin-left: 0.4cqw; cursor: pointer; }
@keyframes rot { to { transform: rotate(360deg); } }
@media (max-width: 900px), (max-aspect-ratio: 4 / 3) { .screen { width: 100%; aspect-ratio: auto; grid-template-rows: auto auto; } .hud { overflow: visible; } .dock.three { grid-template-columns: 1fr; } }
</style>
