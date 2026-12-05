<script setup lang="ts">
// The wide Quiz Showdown studio: a painted set, four cartoon characters, four answer podiums, a big clock and a big
// scoreboard. It SHOWS the state it is given (time, question, picks, points all come from the quiz service) and
// reports the player's clicks. It decides nothing: no scoring, no timer of its own, no answer key.
import { LETTERS, NAMES, standings, timeState, type Player, type RoundResult, type Score } from '~/utils/quiz'
import { QCAST, QCAST_IDS, CONTESTANT_IDS, type QCastId, type QMood, type QView } from '~/utils/qcast'
import { CHAR_FOOT, CHAR_H, CHAR_X, PADS, SPOTS, STAGE_RATIO, TOKEN_SIZE, padAt, padForKey, tokenSpot, type RoundTheme, type SpotId } from '~/utils/studiomap'

const props = defineProps<{
  theme: RoundTheme; moods: Record<QCastId, QMood>; view: QView; topic: string; round: number; rounds: number
  question: { question: string; options: string[] } | null; last: RoundResult | null
  seconds: number | null; total: number; picked: number | null; locked: boolean
  scoreboard: Score[]; gain: Partial<Record<Player, number>> | null; results: RoundResult[]; revealed: number
  bubble: { at: QCastId; who: string; text: string; kind: 'scripted' | 'ai' | 'service' } | null
  speaking: SpotId | null; pins: number[]; strikes: number[]; zoom: boolean; highlighter: boolean; marked: number[]
  compact: boolean; banner: string | null; winners: Player[]
}>()
const emit = defineEmits<{ pick: [n: number]; spot: [id: SpotId]; pin: [n: number]; strike: [n: number]; word: [i: number]; closeBubble: [] }>()

const charSpots = SPOTS.filter((s) => ['host', 'rookie', 'professor', 'joker'].includes(s.id))
const tstate = computed(() => (props.view === 'question' && props.seconds !== null ? timeState(props.seconds) : 'calm'))
const playing = computed(() => props.view === 'question' || props.view === 'locking')
const canPick = computed(() => props.view === 'question' && !props.locked && !!props.question)
const rows = computed(() => standings(props.scoreboard))
const words = computed(() => (props.question?.question ?? '').split(/\s+/).filter(Boolean))
const shown = computed(() => (props.view === 'result' && props.last ? props.last.question : props.question?.question ?? ''))
const options = computed(() => (props.view === 'result' && props.last ? props.last.options : props.question?.options ?? []))
const fontPct = computed(() => { const n = shown.value.length; const base = n < 80 ? 2.3 : n < 140 ? 1.9 : n < 230 ? 1.5 : 1.2; return base * (props.zoom ? 1.22 : 1) })
const padFont = (t: string) => (t.length <= 28 ? 1.2 : t.length <= 64 ? 1 : t.length <= 110 ? 0.82 : 0.7)

const R = 46
const C = 2 * Math.PI * R
const frac = computed(() => (props.seconds === null ? 1 : Math.min(1, Math.max(0, props.seconds / Math.max(props.total, 1)))))
const clockText = computed(() => (props.seconds === null ? '--' : String(props.seconds)))

// ---- characters ----
const actors = computed(() => QCAST_IDS.map((id) => ({ id, x: CHAR_X[id], h: CHAR_H[id], mood: props.moods[id], flip: false })))
const bubbleAt = computed(() => {
  const b = props.bubble
  if (!b) return null
  if (b.at === 'host') return { x: 28, bottom: 52, width: 24 }
  return { x: CHAR_X[b.at], bottom: CHAR_FOOT + CHAR_H[b.at] + 0.5, width: 27 }
})

// ---- answer podiums, token, drag ----
const stageEl = ref<HTMLElement | null>(null)
const drag = ref<{ x: number; y: number } | null>(null)
const over = computed(() => (drag.value ? padAt(drag.value.x, drag.value.y) : null))
const toPct = (e: PointerEvent) => { const r = stageEl.value!.getBoundingClientRect(); return { x: ((e.clientX - r.left) / r.width) * 100, y: ((e.clientY - r.top) / r.height) * 100 } }
function down(e: PointerEvent) { if (!canPick.value) return; (e.currentTarget as HTMLElement).setPointerCapture(e.pointerId); drag.value = toPct(e) }
function move(e: PointerEvent) { if (drag.value) drag.value = toPct(e) }
function up(e: PointerEvent) { if (!drag.value) return; const p = toPct(e); drag.value = null; const n = padAt(p.x, p.y); if (n !== null) emit('pick', n) }
const token = computed(() => {
  if (drag.value) return { l: drag.value.x - TOKEN_SIZE.w / 2, t: drag.value.y - TOKEN_SIZE.h / 2 }
  return tokenSpot(playing.value ? props.picked : null)
})
function onKey(e: KeyboardEvent) {
  if (!canPick.value || e.ctrlKey || e.metaKey || e.altKey) return
  const t = e.target as HTMLElement
  if (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA') return
  const n = padForKeyLocal(e.key)
  if (n === undefined) return
  emit('pick', n); e.preventDefault()
  stageEl.value?.querySelector<HTMLElement>(`[data-pad="${n}"]`)?.focus()
}
const padForKeyLocal = (k: string) => padForKey(k, props.picked)

// ---- result details ----
const pickers = (n: number) => {
  const r = props.last
  if (props.view !== 'result' || !r) return []
  const out: { who: Player; initial: string }[] = []
  ;(['you', ...CONTESTANT_IDS] as Player[]).forEach((p) => {
    const idx = CONTESTANT_IDS.indexOf(p as never)
    if (idx >= 0 && props.revealed <= idx) return // that contestant has not been revealed yet
    if (r.picks[p] === n) out.push({ who: p, initial: p === 'you' ? 'YOU' : NAMES[p].slice(0, 1) })
  })
  return out
}
const progress = ref(false)
const cell = (r: RoundResult, p: Player) => (r.status !== 'scored' || r.rightOption === null ? '·' : r.picks[p] === undefined || r.picks[p] === null ? '–' : r.picks[p] === r.rightOption ? '✓' : '✗')
const who = (p: Player) => NAMES[p]
</script>
<template>
  <div ref="stageEl" class="stage" :class="[`lt-${tstate}`, `th-${theme.motif}`, { locked, up: tstate === 'up', cheer: view === 'final' }]" :style="{ aspectRatio: STAGE_RATIO, '--acc': theme.accent, '--beam': theme.beam }"
    @keydown="onKey" @pointermove="move" @pointerup="up">
    <QuizBackdrop :theme="theme" layer="back" />

    <!-- clock: big and readable. The seconds are the quiz service's own count -->
    <div class="clock" role="timer" :aria-label="seconds === null ? 'No round open' : tstate === 'up' ? 'Time is up' : `${seconds} seconds left`">
      <svg viewBox="0 0 110 110" class="ring" aria-hidden="true"><circle cx="55" cy="55" :r="R" class="track" /><circle cx="55" cy="55" :r="R" class="bar" :stroke-dasharray="C" :stroke-dashoffset="C * (1 - frac)" transform="rotate(-90 55 55)" /></svg>
      <strong class="digits">{{ clockText }}</strong>
      <div class="cinfo"><b>{{ tstate === 'up' && playing ? "TIME'S UP" : seconds === null ? 'STUDIO CLOCK' : 'SECONDS' }}</b><span>Round {{ Math.min(Math.max(round, 1), rounds) }} of {{ rounds }}</span></div>
    </div>

    <!-- question board -->
    <section class="board" :class="{ zoom }" aria-label="Question board">
      <template v-if="view === 'intro' || view === 'setup'">
        <p class="eyebrow">Live in the studio tonight</p><h2 class="logo">QUIZ SHOWDOWN</h2><p class="sub">You vs. Rookie, Professor and Joker</p>
      </template>
      <template v-else-if="view === 'loading'"><p class="eyebrow">{{ theme.name }}</p><h2 class="logo small">Writing the question…</h2><p class="sub">The question writer is on it.</p></template>
      <template v-else-if="view === 'final'">
        <p class="eyebrow">Final result</p>
        <h2 class="logo">{{ winners.length === 1 ? (winners[0] === 'you' ? 'YOU WIN!' : `${NAMES[winners[0]!].toUpperCase()} WINS`) : 'IT\'S A TIE!' }}</h2>
        <p v-if="winners.length > 1" class="sub">{{ winners.map((w) => NAMES[w]).join(' · ') }}</p>
      </template>
      <template v-else>
        <header class="bh"><span class="eyebrow">{{ theme.name }}<template v-if="topic"> · {{ topic }}</template></span>
          <span class="tools" v-if="view === 'question'">
            <button type="button" class="tb" :aria-pressed="zoom" title="Make the question bigger" @click="emit('spot', 'board')">Zoom</button>
          </span>
        </header>
        <p class="q" :style="{ fontSize: `${fontPct}cqw` }">
          <template v-if="view === 'question' && highlighter"><button v-for="(w, i) in words" :key="i" type="button" class="w" :class="{ on: marked.includes(i) }" @click="emit('word', i)">{{ w }} </button></template>
          <template v-else>{{ shown }}</template>
        </p>
        <p v-if="view === 'result' && last && last.status === 'skipped'" class="note">The panel could not answer, so this round was skipped. No points.</p>
        <p v-else-if="view === 'result' && last && last.status === 'disputed'" class="note">The fact checker disagreed with the question, so no points this round.</p>
      </template>
    </section>

    <!-- scoreboard: the studio's real numbers -->
    <section class="score" aria-label="Scoreboard">
      <header><span>SCOREBOARD</span><button v-if="results.length" type="button" class="tb" :aria-pressed="progress" @click="progress = !progress">{{ progress ? 'Standings' : 'Round progress' }}</button></header>
      <ol v-if="!progress" class="rows">
        <TransitionGroup name="rank">
          <li v-for="r in rows" :key="r.player" :class="[r.player, { me: r.player === 'you', win: view === 'final' && winners.includes(r.player) }]">
            <span class="pl">{{ r.place }}</span><span class="nm">{{ NAMES[r.player] }}</span><span v-if="gain && gain[r.player] && view !== 'question'" class="gain">+{{ gain[r.player] }}</span><span class="pt">{{ r.points }}</span>
          </li>
        </TransitionGroup>
        <li v-if="!rows.length" class="empty">Everyone starts on zero.</li>
      </ol>
      <table v-else class="prog" aria-label="Round by round">
        <thead><tr><th /><th v-for="r in results" :key="r.round">R{{ r.round }}</th></tr></thead>
        <tbody><tr v-for="p in (['you', 'rookie', 'professor', 'joker'] as Player[])" :key="p"><th>{{ who(p) }}</th><td v-for="r in results" :key="r.round" :class="cell(r, p) === '✓' ? 'ok' : cell(r, p) === '✗' ? 'no' : ''">{{ cell(r, p) }}</td></tr></tbody>
      </table>
    </section>

    <!-- characters -->
    <div v-for="a in actors" :key="a.id" class="actor" :class="{ talk: a.mood === 'talking' }" :style="{ left: `${a.x}%`, bottom: `${CHAR_FOOT}%`, height: `${a.h}%`, transform: `translateX(-50%) scaleX(${a.flip ? -1 : 1})` }">
      <QuizCharacter :who="a.id" :mood="a.mood" />
    </div>
    <QuizBackdrop class="front" :theme="theme" layer="front" />
    <div v-for="id in ['rookie', 'professor', 'joker'] as const" :key="'n' + id" class="plate" :style="{ left: `${CHAR_X[id]}%` }"><b>{{ QCAST[id].name.toUpperCase() }}</b><span>{{ scoreboard.find((s) => s.player === id)?.points ?? 0 }}</span></div>

    <!-- the four answer podiums. Podium n is option n of the service -->
    <div v-if="question || last" class="pads" :class="{ sealed: view === 'result' }" :role="view === 'question' || view === 'locking' ? 'radiogroup' : 'group'" aria-label="Answer podiums">
      <div v-for="(p, n) in PADS" :key="n" class="pad" :class="{ sel: picked === n && playing, hover: over === n, locked: locked && picked === n, right: view === 'result' && last?.rightOption === n, wrong: view === 'result' && last?.rightOption !== n && last?.picks.you === n, struck: strikes.includes(n) && playing, pinned: pins.includes(n) && playing, dim: view === 'result' && last?.rightOption !== n && last?.picks.you !== n }"
        :style="{ left: `${p.l}%`, top: `${p.t}%`, width: `${p.w}%`, height: `${p.h}%` }">
        <button type="button" class="face" :data-pad="n" role="radio" :aria-checked="picked === n" :disabled="!canPick" :tabindex="compact ? -1 : 0" :aria-hidden="compact || undefined"
          :aria-label="`Podium ${LETTERS[n]}: ${options[n] ?? ''}`" @click="emit('pick', n)">
          <span class="L">{{ LETTERS[n] }}</span>
          <span class="t" :style="{ fontSize: `${padFont(options[n] ?? '')}cqw` }">{{ options[n] }}</span>
        </button>
        <span v-if="pickers(n).length" class="who"><i v-for="w in pickers(n)" :key="w.who" :class="w.who">{{ w.initial }}</i></span>
        <span v-if="view === 'result' && last?.rightOption === n" class="ok">CORRECT</span>
        <span v-if="locked && picked === n" class="stamp">LOCKED</span>
        <span v-if="view === 'question' && !locked" class="marks">
          <button type="button" class="mk" :aria-pressed="pins.includes(n)" :aria-label="`Pin podium ${LETTERS[n]}`" :tabindex="compact ? -1 : 0" @click="emit('pin', n)"><svg viewBox="0 0 16 16"><path d="M5 2h6l-1 5 3 3H3l3-3Z M8 10v5" /></svg></button>
          <button type="button" class="mk" :aria-pressed="strikes.includes(n)" :aria-label="`Rule out podium ${LETTERS[n]}`" :tabindex="compact ? -1 : 0" @click="emit('strike', n)"><svg viewBox="0 0 16 16"><path d="M3 3l10 10M13 3L3 13" /></svg></button>
        </span>
      </div>
    </div>

    <!-- your token: drag it onto a podium, or just click a podium -->
    <div v-if="playing" class="token" :class="{ drag: !!drag, locked, home: picked === null }" :style="{ left: `${token.l}%`, top: `${token.t}%`, width: `${TOKEN_SIZE.w}%`, height: `${TOKEN_SIZE.h}%` }"
      aria-hidden="true" @pointerdown="down"><span>YOU</span></div>
    <p v-if="playing && picked === null" class="home-hint">Drag your token to a podium<br>or press A, B, C or D</p>

    <!-- stage lighting and big moments -->
    <div class="lights" />
    <div v-if="view === 'question' && tstate === 'up'" class="stampup" role="status">TIME'S UP!</div>
    <div v-if="locked" class="waiting" role="status"><i /><span>The panel is answering…</span></div>
    <Transition name="ban"><p v-if="banner" :key="banner" class="banner">{{ banner }}</p></Transition>

    <QuizBubble v-if="bubble && bubbleAt" :key="bubble.text" :who="bubble.who" :text="bubble.text" :kind="bubble.kind" :x="bubbleAt.x" :bottom="bubbleAt.bottom" :width="bubbleAt.width" @close="emit('closeBubble')" />

    <button v-for="s in charSpots" :key="s.id" type="button" class="hot" :class="[s.id, { on: speaking === s.id }]" :data-spot="s.id"
      :style="{ left: `${s.box.l}%`, top: `${s.box.t}%`, width: `${s.box.w}%`, height: `${s.box.h}%` }" :aria-label="`${s.name}: ${s.verb}`" @click="emit('spot', s.id)"><span class="label">{{ s.name }}<small>{{ s.verb }}</small></span></button>
    <slot />
  </div>
</template>
<style scoped>
.stage { position: relative; width: 100%; container-type: inline-size; overflow: hidden; border-radius: 1.4cqw; background: #0b0820; box-shadow: 0 1.2cqw 3cqw rgba(0, 0, 0, 0.55), inset 0 0 0 0.25cqw #000; isolation: isolate; --lt: transparent; }
.eyebrow { margin: 0; font-size: 0.85cqw; letter-spacing: 0.2em; text-transform: uppercase; font-weight: 800; color: var(--acc); }
.tb { font: inherit; font-size: 0.85cqw; font-weight: 800; color: #0b0a1f; background: var(--beam); border: 0; border-radius: 99px; padding: 0.25cqw 0.9cqw; cursor: pointer; } .tb[aria-pressed='true'] { background: #fff; box-shadow: 0 0 0.8cqw var(--acc); }

/* clock */
.clock, .board, .score { box-sizing: border-box; }
.clock { position: absolute; left: 1.5%; top: 3%; width: 17%; height: 30%; z-index: 2; display: grid; grid-template-columns: auto 1fr; align-items: center; gap: 0.6cqw; padding: 0 0.8cqw; --c: var(--acc); }
.ring { width: 8.6cqw; height: 8.6cqw; } .track { fill: #0b0a1f; stroke: #2a2860; stroke-width: 9; } .bar { fill: none; stroke: var(--c); stroke-width: 9; stroke-linecap: round; transition: stroke-dashoffset 0.3s linear, stroke 0.3s; filter: drop-shadow(0 0 0.5cqw var(--c)); }
.digits { position: absolute; left: 0.8cqw; width: 8.6cqw; text-align: center; font-size: 3.6cqw; line-height: 1; color: var(--c); font-variant-numeric: tabular-nums; text-shadow: 0 0 1cqw var(--c); }
.cinfo { display: grid; gap: 0.2cqw; } .cinfo b { font-size: 0.85cqw; letter-spacing: 0.14em; color: var(--c); } .cinfo span { font-size: 0.8cqw; color: #cfc9ff; }
.lt-low .clock { --c: #ffd84d; } .lt-critical .clock { --c: #ff5c5c; animation: shake 0.5s ease-in-out infinite; } .lt-up .clock { --c: #ff5c5c; }

/* board */
.board { position: absolute; left: 21%; top: 3%; width: 41.5%; height: 38%; z-index: 2; padding: 0.9cqw 1.4cqw; overflow: auto; display: grid; align-content: center; gap: 0.5cqw; text-align: center; scrollbar-width: thin; }
.bh { display: flex; justify-content: space-between; gap: 0.6cqw; align-items: center; text-align: left; position: sticky; top: 0; }
.logo { margin: 0; font-size: 4.4cqw; font-weight: 900; letter-spacing: 0.05em; line-height: 1; background: linear-gradient(90deg, #fff, var(--beam) 50%, var(--acc)); -webkit-background-clip: text; background-clip: text; color: transparent; filter: drop-shadow(0 0 1cqw var(--acc)); } .logo.small { font-size: 2.4cqw; }
.sub { margin: 0; font-size: 1.1cqw; letter-spacing: 0.2em; text-transform: uppercase; color: #ffd84d; font-weight: 700; }
.q { margin: 0; font-weight: 800; line-height: 1.25; color: #fff; text-wrap: balance; }
.w { font: inherit; color: inherit; background: transparent; border: 0; padding: 0 0.1em; cursor: pointer; border-radius: 0.2em; } .w:hover { background: rgba(255, 255, 255, 0.18); } .w.on { background: #ffd84d; color: #0b0a1f; }
.note { margin: 0; font-size: 0.95cqw; color: #ffd84d; font-weight: 700; }

/* scoreboard */
.score { position: absolute; left: 64.5%; top: 3%; width: 34.5%; height: 31%; z-index: 2; padding: 0.7cqw 1.1cqw; display: grid; grid-template-rows: auto 1fr; gap: 0.4cqw; overflow: hidden; }
.score header { display: flex; justify-content: space-between; align-items: center; font-size: 0.85cqw; letter-spacing: 0.16em; font-weight: 800; color: var(--acc); }
.rows { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.18cqw; align-content: start; }
.rows li { display: grid; grid-template-columns: 2cqw 1fr auto auto; gap: 0.6cqw; align-items: center; padding: 0.08cqw 0.7cqw; border-radius: 0.7cqw; background: rgba(255, 255, 255, 0.07); font-size: 1cqw; font-weight: 700; color: #fff; }
.rows li.me { box-shadow: inset 0 0 0 0.15cqw var(--acc); } .rows li.win { background: rgba(255, 216, 77, 0.28); box-shadow: 0 0 1cqw #ffd84d; } .rows .empty { display: block; color: #cfc9ff; font-weight: 600; }
.pl { width: 1.6cqw; height: 1.6cqw; border-radius: 50%; background: #2a2870; display: grid; place-items: center; font-size: 0.95cqw; } .pt { font-size: 1.25cqw; font-weight: 900; min-width: 2.4ch; text-align: right; font-variant-numeric: tabular-nums; }
.gain { color: #4dffb0; font-weight: 900; animation: pop 0.5s ease; }
.rank-move { transition: transform 0.5s ease; }
.prog { width: 100%; border-collapse: collapse; font-size: 1cqw; color: #fff; text-align: center; } .prog th { text-align: left; font-weight: 700; padding: 0.15cqw 0.4cqw; } .prog thead th { text-align: center; color: var(--acc); } .prog td { padding: 0.15cqw; } .prog .ok { color: #4dffb0; font-weight: 900; } .prog .no { color: #ff7a8a; font-weight: 900; }

/* characters and desks */
.actor { position: absolute; aspect-ratio: 300 / 440; z-index: 3; will-change: transform; }
.front { z-index: 4; pointer-events: none; }
.plate { position: absolute; z-index: 5; bottom: 3.4%; transform: translateX(-50%); width: 10cqw; display: flex; justify-content: space-between; align-items: center; padding: 0.15cqw 0.9cqw; font-size: 0.95cqw; font-weight: 900; letter-spacing: 0.08em; color: #fff; pointer-events: none; }
.plate span { font-size: 1.7cqw; color: var(--beam); font-variant-numeric: tabular-nums; }

/* podiums */
.pads { position: absolute; inset: 0; z-index: 6; pointer-events: none; }
.pad { position: absolute; pointer-events: auto; border-radius: 1cqw; transition: transform 0.2s, opacity 0.3s, filter 0.3s; }
.face { all: unset; box-sizing: border-box; cursor: pointer; position: absolute; inset: 0; display: grid; grid-template-columns: auto 1fr; align-content: start; gap: 0.4cqw; padding: 0.6cqw 0.7cqw; border-radius: inherit; color: #fff; background: linear-gradient(#2b2a78, #1a1850); box-shadow: 0 0 0 0.2cqw var(--acc), 0 0.5cqw 0 #07051a, 0 0 1.4cqw color-mix(in srgb, var(--acc) 40%, transparent); transition: box-shadow 0.2s, transform 0.2s, background 0.2s; }
.face:focus-visible { outline: 0.3cqw solid #fff; outline-offset: 0.2cqw; }
.pad:hover:not(.struck) .face, .pad.hover .face { transform: translateY(-0.6cqw); box-shadow: 0 0 0 0.25cqw #fff, 0 0.6cqw 0 #07051a, 0 0 2cqw var(--acc); }
.face:disabled { cursor: default; }
.L { width: 2.1cqw; height: 2.1cqw; border-radius: 50%; display: grid; place-items: center; background: var(--acc); color: #0b0a1f; font-weight: 900; font-size: 1.2cqw; }
.t { font-weight: 700; line-height: 1.22; overflow: hidden; display: -webkit-box; -webkit-line-clamp: 6; line-clamp: 6; -webkit-box-orient: vertical; align-self: center; grid-column: 1 / -1; padding-top: 0.1cqw; }
.pad.sel .face { background: linear-gradient(#ffe68a, #f2b632); color: #1a1030; box-shadow: 0 0 0 0.3cqw #fff, 0 0.5cqw 0 #8a5a00, 0 0 2.4cqw #ffd84d; transform: translateY(-0.5cqw); } .pad.sel .L { background: #1a1030; color: #ffd84d; }
.pad.pinned .face { box-shadow: 0 0 0 0.3cqw #4dffb0, 0 0.5cqw 0 #07051a, 0 0 1.4cqw #4dffb0; }
.pad.struck { opacity: 0.4; } .pad.struck .t { text-decoration: line-through; }
.pad.locked .face { animation: slam 0.5s cubic-bezier(0.3, 1.6, 0.5, 1); }
.sealed .face { cursor: default; } .pad.right .face { background: linear-gradient(#aaffd3, #2fcf86); color: #06281a; box-shadow: 0 0 0 0.3cqw #fff, 0 0 2.4cqw #4dffb0; animation: pop 0.5s ease; } .pad.right .L { background: #06281a; color: #4dffb0; }
.pad.wrong .face { background: linear-gradient(#ffc2cc, #e0506a); color: #34040f; box-shadow: 0 0 0 0.3cqw #fff, 0 0 1.6cqw #ff5c8a; } .pad.dim { filter: saturate(0.4) brightness(0.8); }
.pad .ok { position: absolute; left: 50%; top: -1.6cqw; transform: translateX(-50%); background: #4dffb0; color: #06281a; font-size: 0.8cqw; font-weight: 900; letter-spacing: 0.12em; padding: 0.15cqw 0.7cqw; border-radius: 99px; }
.who { position: absolute; left: 0.3cqw; right: 0.3cqw; bottom: -1.8cqw; display: flex; gap: 0.25cqw; justify-content: center; } .who i { font-style: normal; font-size: 0.8cqw; font-weight: 900; padding: 0.1cqw 0.5cqw; border-radius: 99px; background: #fff; color: #0b0a1f; } .who i.you { background: #ffd84d; } .who i.rookie { background: #ff7a59; } .who i.professor { background: #3de2ff; } .who i.joker { background: #ff5cc8; }
.stamp { position: absolute; left: 50%; top: 42%; transform: translate(-50%, -50%) rotate(-10deg); font-size: 1.7cqw; font-weight: 900; letter-spacing: 0.1em; color: #ff5c5c; border: 0.25cqw solid #ff5c5c; border-radius: 0.5cqw; padding: 0.1cqw 0.8cqw; background: rgba(11, 10, 31, 0.78); animation: stampin 0.4s cubic-bezier(0.3, 1.8, 0.5, 1); pointer-events: none; }
.marks { position: absolute; right: 0.4cqw; top: 0.4cqw; display: flex; gap: 0.25cqw; }
.mk { all: unset; cursor: pointer; width: 1.7cqw; height: 1.7cqw; border-radius: 50%; display: grid; place-items: center; background: rgba(0, 0, 0, 0.45); } .mk svg { width: 1cqw; height: 1cqw; fill: none; stroke: #fff; stroke-width: 1.6; stroke-linecap: round; stroke-linejoin: round; } .mk[aria-pressed='true'] { background: #4dffb0; } .mk[aria-pressed='true'] svg { stroke: #06281a; } .mk:focus-visible { outline: 0.2cqw solid #fff; }

/* token */
.token { position: absolute; z-index: 8; display: grid; place-items: center; border-radius: 50%; background: radial-gradient(circle at 35% 30%, #fff6b0, #ffd84d 55%, #c98e00); border: 0.25cqw solid #1a1030; box-shadow: 0 0.5cqw 0 rgba(0, 0, 0, 0.45), 0 0 1.4cqw #ffd84d; font-weight: 900; font-size: 1.1cqw; color: #1a1030; cursor: grab; touch-action: none; transition: left 0.35s cubic-bezier(0.3, 1.4, 0.5, 1), top 0.35s cubic-bezier(0.3, 1.4, 0.5, 1); aspect-ratio: 1; height: auto !important; }
.token.drag { transition: none; cursor: grabbing; transform: scale(1.12); } .token.locked { cursor: default; filter: saturate(0.6); animation: slam 0.5s cubic-bezier(0.3, 1.6, 0.5, 1); }
.home-hint { position: absolute; left: 51%; top: 85%; margin: 0; z-index: 7; font-size: 0.95cqw; line-height: 1.3; color: #cfc9ff; pointer-events: none; }

/* light and drama */
.lights { position: absolute; inset: 0; z-index: 7; pointer-events: none; transition: background 0.4s; }
.lt-low .lights { background: radial-gradient(ellipse at 50% 20%, transparent 40%, rgba(255, 190, 40, 0.16)); } .lt-critical .lights { animation: alarm 0.8s ease-in-out infinite; } .lt-up .lights { background: rgba(140, 0, 20, 0.34); }
.stage.locked .lights { background: radial-gradient(ellipse at 45% 70%, rgba(255, 255, 255, 0.14), rgba(5, 3, 15, 0.5) 75%); }
.stampup { position: absolute; left: 50%; top: 22%; transform: translate(-50%, -50%) rotate(-6deg); z-index: 10; font-size: 7cqw; font-weight: 900; letter-spacing: 0.06em; color: #ff5c5c; -webkit-text-stroke: 0.25cqw #fff; text-shadow: 0 0 2cqw #ff2d2d; animation: stampin 0.5s cubic-bezier(0.3, 1.8, 0.5, 1); pointer-events: none; }
.waiting { position: absolute; left: 41%; top: 88%; transform: translateX(-50%); z-index: 9; display: flex; gap: 0.7cqw; align-items: center; background: rgba(11, 10, 31, 0.92); color: #fff; font-weight: 800; font-size: 1.15cqw; border: 0.15cqw solid var(--acc); border-radius: 99px; padding: 0.4cqw 1.4cqw; }
.waiting i { width: 1.2cqw; height: 1.2cqw; border-radius: 50%; border: 0.25cqw solid #3a3880; border-top-color: var(--acc); animation: rot 0.9s linear infinite; }
.banner { position: absolute; left: 50%; top: 40%; transform: translateX(-50%); z-index: 11; margin: 0; padding: 0.6cqw 3cqw; font-size: 2.4cqw; font-weight: 900; letter-spacing: 0.14em; text-transform: uppercase; color: #0b0a1f; background: var(--beam); border: 0.3cqw solid #fff; box-shadow: 0 0 3cqw var(--acc); white-space: nowrap; clip-path: polygon(2% 0, 100% 0, 98% 100%, 0 100%); pointer-events: none; }
.ban-enter-active, .ban-leave-active { transition: opacity 0.4s, transform 0.4s; } .ban-enter-from { opacity: 0; transform: translateX(-50%) scale(0.7); } .ban-leave-to { opacity: 0; transform: translateX(-50%) translateY(-1cqw); }

/* hotspots on the characters */
.hot { position: absolute; z-index: 9; background: transparent; border: 0; border-radius: 1.2cqw; cursor: pointer; padding: 0; font: inherit; color: inherit; }
.hot:hover, .hot:focus-visible, .hot.on { outline: 0.28cqw solid rgba(255, 226, 122, 0.95); outline-offset: -0.1cqw; background: rgba(255, 226, 122, 0.1); }
.label { position: absolute; left: 50%; bottom: 100%; transform: translate(-50%, 0.4cqw); display: grid; gap: 0.1cqw; text-align: center; white-space: nowrap; background: #fffdf6; color: #1a1030; font-size: 1cqw; font-weight: 800; padding: 0.35cqw 0.9cqw; border-radius: 99px; border: 0.2cqw solid #1a1030; opacity: 0; pointer-events: none; transition: opacity 0.15s; }
.hot.host .label { left: 100%; bottom: auto; top: 6%; transform: none; }
.label small { font-weight: 600; font-size: 0.8cqw; color: #6a5a88; } .hot:hover .label, .hot:focus-visible .label { opacity: 1; }

@keyframes shake { 25% { transform: translateX(-0.2cqw); } 75% { transform: translateX(0.2cqw); } }
@keyframes alarm { 50% { background: radial-gradient(ellipse at 50% 20%, transparent 30%, rgba(255, 40, 40, 0.3)); } }
@keyframes slam { 0% { transform: translateY(-2cqw) scale(1.3); } 100% { transform: none; } }
@keyframes stampin { from { opacity: 0; transform: translate(-50%, -50%) rotate(-10deg) scale(2.4); } to { opacity: 1; } }
@keyframes pop { from { transform: scale(1.5); opacity: 0; } to { transform: none; opacity: 1; } }
@keyframes rot { to { transform: rotate(360deg); } }
@media (prefers-reduced-motion: reduce) { .clock, .lights, .token, .pad, .face, .stamp, .stampup, .gain, .waiting i { animation: none !important; transition: none !important; } }
</style>
