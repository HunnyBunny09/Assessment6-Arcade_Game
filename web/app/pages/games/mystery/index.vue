<script setup lang="ts">
import { badgeColor, lineKind, speakerLabel } from '~/utils/mystery'
import { ASK_CHIPS, CASE_TOPICS, COMPARE_CHIPS, FILES_TIP, buildHints, lastFilesMissed, usedTopics, type HintGo } from '~/utils/notebook'
import type { SceneTarget } from '~/utils/mansion'
definePageMeta({ layout: 'game' })
// the whole page takes on this game's colours (see .theme-mystery in the design system)
useHead({ title: 'Midnight Mansion · PlayHaven Arcade', bodyAttrs: { class: 'theme-mystery' } })

const m = useMystery()
const { game } = m
onMounted(() => { m.open() })

type Tab = 'ask' | 'compare' | 'search' | 'files' | 'accuse'
const tab = ref<Tab>('ask')
const suspect = ref(''); const second = ref(''); const question = ref(''); const room = ref(''); const weapon = ref(''); const accused = ref('')

const playing = computed(() => game.value?.status === 'playing')
const maxLen = computed(() => game.value?.max_question_length ?? 200)
const tooLong = computed(() => question.value.trim().length > maxLen.value)
const nameOf = (id: string) => game.value?.suspects.find((s) => s.id === id)?.name ?? ''
const canAsk = computed(() => !m.busy.value && !!suspect.value && question.value.trim().length > 0 && !tooLong.value && (game.value?.questions_left ?? 0) >= 1)
const canCompare = computed(() => !m.busy.value && !!suspect.value && !!second.value && suspect.value !== second.value
  && question.value.trim().length > 0 && !tooLong.value && (game.value?.questions_left ?? 0) >= 2)
const canFiles = computed(() => !m.busy.value && question.value.trim().length > 0 && !tooLong.value)
const frozen = computed(() => !!game.value?.confirm)

// who is currently answering (for the speech bubble in the 3D scene)
const answering = ref<string[]>([])
async function doAsk() {
  const q = question.value; question.value = ''
  answering.value = [suspect.value]
  await m.ask(suspect.value, nameOf(suspect.value), q)
  answering.value = []
}
async function doCompare() {
  const q = question.value; question.value = ''
  answering.value = [suspect.value, second.value]
  await m.compare([suspect.value, second.value], `${nameOf(suspect.value)} and ${nameOf(second.value)}`, q)
  answering.value = []
}
async function doFiles() { const q = question.value; question.value = ''; await m.files(q) }

// ---- the notebook: question chips, case-file topics, the hint helper
const sendNow = ref(false)
function useChip(text: string) {
  question.value = text
  if (!sendNow.value) { document.getElementById('q')?.focus(); return }
  if (tab.value === 'ask' && canAsk.value) doAsk()
  else if (tab.value === 'compare' && canCompare.value) doCompare()
  else if (tab.value === 'files' && canFiles.value) doFiles()
}
const chips = computed(() => (tab.value === 'compare' ? COMPARE_CHIPS : ASK_CHIPS))
const topicsUsed = computed(() => (game.value ? usedTopics(game.value) : new Set<string>()))
const filesMissed = computed(() => !!game.value && lastFilesMissed(game.value))

const hints = computed(() => (game.value ? buildHints(game.value) : []))
const hintOpen = ref(false)
const hintIndex = ref(0)
const hint = computed(() => hints.value[hintIndex.value % Math.max(1, hints.value.length)] ?? null)
watch(() => hints.value.map((h) => h.id).join('|'), () => { hintIndex.value = 0 })
function takeHint(go: HintGo) {
  if (go.tab === 'search') room.value = go.room
  else if (go.tab === 'ask') suspect.value = go.suspect
  else if (go.tab === 'files') question.value = go.query
  tab.value = go.tab
  nextTick(() => document.getElementById('q')?.focus())
}
const colorFor = (who: string) => (game.value ? badgeColor(game.value, who) : '#9a8fc0')
const liveColor = computed(() => colorFor(m.liveWho.value))
// ---- 3D <-> side panel sync. The scene only points at things; every action still goes through the same buttons and calls.
const activeIds = computed(() => (tab.value === 'ask' ? [suspect.value] : tab.value === 'compare' ? [suspect.value, second.value] : []).filter(Boolean))
const focus = computed<SceneTarget | null>(() => {
  if (!playing.value) return null
  if ((tab.value === 'ask' || tab.value === 'compare') && suspect.value) return { kind: 'suspect', id: suspect.value }
  if (tab.value === 'search' && room.value) return { kind: 'room', id: room.value }
  if (tab.value === 'files') return { kind: 'files', id: 'files' }
  return null
})
const speaking = computed(() => (m.busy.value ? answering.value : []))
const canInteract = computed(() => playing.value && !frozen.value && !m.busy.value)

function select(target: SceneTarget) {
  if (target.kind === 'suspect') { suspect.value = target.id; if (tab.value !== 'ask' && tab.value !== 'compare') tab.value = 'ask' }
  else if (target.kind === 'room') { room.value = target.id; tab.value = 'search' }
  else tab.value = 'files'
}
// Walking up to something selects it, but never while you are typing a question, a call is running, or you are accusing.
function onNear(target: SceneTarget | null) {
  if (!target || !canInteract.value || tab.value === 'accuse' || question.value.trim() !== '') return
  select(target)
}
async function onInteract(target: SceneTarget) {
  if (!canInteract.value) return
  select(target)
  if (target.kind === 'room' && !game.value?.searched.includes(target.id)) { await m.search(target.id); return }
  await nextTick()
  document.getElementById('q')?.focus()
}
const onPick = (target: SceneTarget) => { if (canInteract.value) select(target) }

// a short glow in the scene when a search turns up something new
const found = ref<string | null>(null)
let foundTimer: ReturnType<typeof setTimeout> | undefined
watch(() => game.value?.searched, (now, before) => {
  if (!now || !before) return
  const added = now.find((id) => !before.includes(id))
  if (!added) return
  found.value = added
  clearTimeout(foundTimer)
  foundTimer = setTimeout(() => { found.value = null }, 3500)
})
onBeforeUnmount(() => clearTimeout(foundTimer))

const tabs: { id: Tab; label: string }[] = [
  { id: 'ask', label: 'Question' }, { id: 'compare', label: 'Compare' }, { id: 'search', label: 'Search' },
  { id: 'files', label: 'Case files' }, { id: 'accuse', label: 'Accuse' },
]
const log = ref<HTMLElement | null>(null)
watch(() => [game.value?.history.length, m.live.value], () => nextTick(() => { if (log.value) log.value.scrollTop = log.value.scrollHeight }))
</script>

<template>
  <section class="mystery">
    <div class="titlebar">
      <NuxtLink to="/" class="back">← Back to Games</NuxtLink>
      <h1>Midnight Mansion</h1>
      <span v-if="game" class="count" :class="{ low: game.questions_left <= 3 }">{{ game.questions_left }} of 12 questions left</span>
    </div>

    <StatusBanner v-if="m.error.value" kind="error" :text="m.error.value" />
    <StatusBanner v-if="m.loading.value" kind="info" text="Loading your case…" />

    <div v-if="!game && !m.loading.value" class="card start">
      <h2>Death at Blackthorn Manor</h2>
      <p>A storm batters the manor and Lord Edmund is dead. Question five suspects, search the rooms, read the files, then name the killer and the weapon. You have 12 questions.</p>
      <button class="btn" :disabled="m.busy.value" @click="m.start()">{{ m.busy.value ? 'Please wait…' : 'Start investigation' }}</button>
    </div>

    <div v-if="game" class="board">
      <div class="scene">
        <SceneShell :rooms="game.rooms" :suspects="game.suspects" :searched="game.searched" :active="activeIds" :focus="focus"
          :speaking="speaking" :found="found" :can-interact="canInteract"
          @near="onNear" @interact="onInteract" @pick="onPick" />
      </div>

      <div class="panel card">
        <div class="toolbar">
          <details class="intro">
            <summary>{{ game.title }}</summary>
            <p>{{ game.intro }}</p>
          </details>
          <button v-if="playing && hints.length" class="btn ghost small" type="button" :aria-expanded="hintOpen" @click="hintOpen = !hintOpen">💡 Hint</button>
        </div>

        <div v-if="hintOpen && hint && playing" class="hintbox" role="status">
          <p>{{ hint.text }}</p>
          <div class="row">
            <button class="btn small" type="button" @click="takeHint(hint.go); hintOpen = false">Take me there</button>
            <button v-if="hints.length > 1" class="btn ghost small" type="button" @click="hintIndex++">Another hint ({{ (hintIndex % hints.length) + 1 }} of {{ hints.length }})</button>
          </div>
          <p class="hint">Hints are free. They only point at things you have not tried yet.</p>
        </div>

        <details class="pinned" open>
          <summary>Clues found: <strong>{{ game.clues.length }}</strong> · Rooms searched: <strong>{{ game.searched.length }} of {{ game.rooms.length }}</strong></summary>
          <ol v-if="game.clues.length" class="cluelist">
            <li v-for="(c, i) in game.clues" :key="c.id"><b>{{ i + 1 }}</b> {{ c.text }}</li>
          </ol>
          <p v-else class="hint">Nothing yet. Search a room, or read the case files.</p>
        </details>

        <div v-if="game.status !== 'playing'" class="result" :class="game.status">
          <h2>{{ game.status === 'won' ? 'Case solved!' : 'Case lost' }}</h2>
          <p>{{ game.status === 'won' ? 'Your reasoning held up.' : 'The evidence did not support your accusation.' }}</p>
          <div class="row">
            <button class="btn" :disabled="m.busy.value" @click="m.again()">Play again</button>
            <NuxtLink class="btn ghost" to="/games/mystery/leaderboard">See the leaderboard</NuxtLink>
          </div>
        </div>

        <div ref="log" class="log" aria-live="polite">
          <p v-for="(line, i) in game.history" :key="i" class="line" :class="`kind-${lineKind(line.who)}`" :style="{ '--tone': colorFor(line.who) }">
            <span class="badge">{{ speakerLabel(line.who) }}</span> {{ line.text }}
          </p>
          <p v-if="m.busy.value && m.live.value" class="line live kind-suspect" :style="{ '--tone': liveColor }"><span class="badge">{{ m.liveWho.value }}</span> {{ m.live.value }}▌</p>
        </div>
        <p v-if="m.busy.value" class="progress" role="status">{{ m.progress.value }}</p>

        <div v-if="game.confirm" class="confirm" role="alertdialog" aria-label="Confirm accusation">
          <p><strong>{{ game.confirm.question }}</strong> Accuse <em>{{ game.confirm.suspect }}</em> with the <em>{{ game.confirm.weapon }}</em>?</p>
          <div class="row">
            <button class="btn" :disabled="m.busy.value" @click="m.confirm(true)">Yes, accuse</button>
            <button class="btn ghost" :disabled="m.busy.value" @click="m.confirm(false)">Not yet</button>
          </div>
        </div>

        <template v-if="playing && !frozen">
          <div class="tabs" role="tablist">
            <button v-for="t in tabs" :key="t.id" role="tab" :aria-selected="tab === t.id" @click="tab = t.id">{{ t.label }}</button>
          </div>

          <div v-if="tab === 'ask' || tab === 'compare'" class="field">
            <label for="who">{{ tab === 'ask' ? 'Who do you question?' : 'First suspect' }}</label>
            <select id="who" v-model="suspect">
              <option disabled value="">Choose a suspect</option>
              <option v-for="s in game.suspects" :key="s.id" :value="s.id">{{ s.name }} — {{ s.role }}</option>
            </select>
          </div>
          <div v-if="tab === 'compare'" class="field">
            <label for="who2">Second suspect</label>
            <select id="who2" v-model="second">
              <option disabled value="">Choose a suspect</option>
              <option v-for="s in game.suspects" :key="s.id" :value="s.id" :disabled="s.id === suspect">{{ s.name }}</option>
            </select>
            <span class="hint">Comparing uses two questions.</span>
          </div>
          <div v-if="tab === 'ask' || tab === 'compare' || tab === 'files'" class="field">
            <label for="q">{{ tab === 'files' ? 'What do you want to look up in the case files?' : 'Your question' }}</label>
            <input id="q" v-model="question" :maxlength="maxLen + 50" autocomplete="off" @keyup.enter="tab === 'ask' && canAsk ? doAsk() : tab === 'compare' && canCompare ? doCompare() : tab === 'files' && canFiles ? doFiles() : null">
            <span class="hint" :class="{ bad: tooLong }">{{ question.trim().length }} / {{ maxLen }}</span>
          </div>

          <div v-if="tab === 'ask' || tab === 'compare'" class="chips" aria-label="Quick questions">
            <button v-for="c in chips" :key="c" type="button" class="chip" :disabled="m.busy.value" @click="useChip(c)">{{ c }}</button>
          </div>
          <template v-if="tab === 'files'">
            <StatusBanner v-if="filesMissed" kind="info" :text="`No file matched that. ${FILES_TIP} Try a topic below.`" />
            <p v-else class="hint">{{ FILES_TIP }}</p>
            <div class="chips" aria-label="Case file topics">
              <button v-for="t in CASE_TOPICS" :key="t.query" type="button" class="chip" :class="{ used: topicsUsed.has(t.query) }"
                :disabled="m.busy.value" :title="topicsUsed.has(t.query) ? 'Already read' : ''" @click="useChip(t.query)">{{ t.label }}{{ topicsUsed.has(t.query) ? ' ✔' : '' }}</button>
            </div>
          </template>
          <label v-if="tab === 'ask' || tab === 'compare' || tab === 'files'" class="hint sendnow"><input v-model="sendNow" type="checkbox"> Send straight away when I tap a chip</label>

          <button v-if="tab === 'ask'" class="btn" :disabled="!canAsk" @click="doAsk">Ask</button>
          <button v-if="tab === 'compare'" class="btn" :disabled="!canCompare" @click="doCompare">Compare their stories</button>
          <button v-if="tab === 'files'" class="btn" :disabled="!canFiles" @click="doFiles">Search the files</button>

          <div v-if="tab === 'search'" class="field">
            <label for="room">Which room do you search?</label>
            <div class="chips" aria-label="Rooms">
              <button v-for="r in game.rooms" :key="r.id" type="button" class="chip" :class="{ used: game.searched.includes(r.id), on: room === r.id }" @click="room = r.id">
                {{ r.name }}{{ game.searched.includes(r.id) ? ' ✔' : '' }}
              </button>
            </div>
            <select id="room" v-model="room">
              <option disabled value="">Choose a room</option>
              <option v-for="r in game.rooms" :key="r.id" :value="r.id">{{ r.name }}{{ game.searched.includes(r.id) ? ' (searched)' : '' }}</option>
            </select>
            <button class="btn" :disabled="m.busy.value || !room" @click="m.search(room)">{{ game.searched.includes(room) ? 'Search again' : 'Search' }}</button>
          </div>

          <div v-if="tab === 'accuse'" class="accuse">
            <div class="field">
              <label for="as">The killer</label>
              <select id="as" v-model="accused"><option disabled value="">Choose a suspect</option><option v-for="s in game.suspects" :key="s.id" :value="s.id">{{ s.name }}</option></select>
            </div>
            <div class="field">
              <label for="aw">The weapon</label>
              <select id="aw" v-model="weapon"><option disabled value="">Choose a weapon</option><option v-for="w in game.weapons" :key="w.id" :value="w.id">{{ w.name }}</option></select>
            </div>
            <button class="btn" :disabled="m.busy.value || !accused || !weapon" @click="m.accuse(accused, weapon)">Make my accusation</button>
            <p class="hint">You will be asked to confirm before it counts.</p>
          </div>
        </template>

      </div>
    </div>
  </section>
</template>

<style scoped>
.mystery { display: flex; flex-direction: column; gap: 0.5rem; min-height: calc(100vh - 3.4rem); }
.titlebar { display: flex; align-items: baseline; gap: 1rem; flex-wrap: wrap; }
.titlebar h1 { font-size: 1.25rem; margin: 0; }
.back { font-size: 0.9rem; }
.count { margin-left: auto; color: var(--muted); font-size: 0.9rem; } .count.low { color: var(--warn); }
.start { max-width: 640px; }
.board { flex: 1; display: grid; grid-template-columns: minmax(0, 65fr) minmax(330px, 35fr); gap: 0.9rem; min-height: 0; height: calc(100vh - 6.2rem); min-height: 520px; }
.scene { min-width: 0; height: 100%; }
.panel { display: flex; flex-direction: column; gap: 0.7rem; min-height: 0; height: 100%; overflow-y: auto; padding: 1rem; }
.intro { color: var(--muted); font-size: 0.88rem; }
.intro summary { cursor: pointer; font-weight: 700; color: var(--text); }
.intro p { margin: 0.4rem 0 0; }
.log { flex: 1 1 140px; min-height: 120px; overflow: auto; background: var(--bg-2); border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 0.7rem; }
.toolbar { display: flex; gap: 0.6rem; align-items: flex-start; justify-content: space-between; }
.small { padding: 0.3rem 0.75rem; font-size: 0.85rem; }
.hintbox { border: 1px solid var(--accent-2); background: color-mix(in srgb, var(--accent-2) 10%, transparent); border-radius: var(--radius-sm); padding: 0.6rem 0.8rem; display: grid; gap: 0.4rem; }
.hintbox p { margin: 0; }
.pinned { position: sticky; top: -1rem; z-index: 2; background: var(--surface); border: 1px solid var(--accent); border-radius: var(--radius-sm); padding: 0.4rem 0.7rem; margin-top: -0.2rem; }
.pinned summary { cursor: pointer; font-size: 0.88rem; color: var(--muted); }
.pinned strong { color: var(--accent); }
.cluelist { margin: 0.4rem 0 0; padding: 0; list-style: none; max-height: 7.5rem; overflow: auto; display: grid; gap: 0.3rem; font-size: 0.84rem; color: var(--text); }
.cluelist b { display: inline-grid; place-items: center; width: 1.2rem; height: 1.2rem; border-radius: 50%; background: var(--accent); color: var(--accent-ink); font-size: 0.72rem; margin-right: 0.3rem; }
.line { margin: 0 0 0.45rem; padding: 0.3rem 0.55rem; border-left: 3px solid var(--tone, var(--line)); background: color-mix(in srgb, var(--tone, #000) 9%, transparent); border-radius: 0 6px 6px 0; }
.badge { display: inline-block; font-size: 0.7rem; font-weight: 800; text-transform: uppercase; letter-spacing: 0.04em; padding: 0.05rem 0.45rem; border-radius: 999px; background: var(--tone); color: #0b0a10; margin-right: 0.25rem; }
.line.kind-you { opacity: 0.88; } .line.kind-clue { background: color-mix(in srgb, var(--tone) 18%, transparent); font-weight: 600; }
.line.kind-narrator { font-style: italic; color: var(--muted); }
.chips { display: flex; flex-wrap: wrap; gap: 0.35rem; }
.chip { font: inherit; font-size: 0.8rem; cursor: pointer; color: var(--text); background: var(--bg-2); border: 1px solid var(--line); border-radius: 999px; padding: 0.2rem 0.65rem; }
.chip:hover:not(:disabled) { border-color: var(--accent-2); }
.chip.used { color: var(--muted); border-style: dashed; } .chip.on { border-color: var(--accent); background: var(--surface-2); }
.chip:disabled { opacity: 0.5; cursor: not-allowed; }
.sendnow { display: flex; gap: 0.4rem; align-items: center; }
.progress { color: var(--accent-2); margin: 0; }
.row { display: flex; gap: 0.5rem; flex-wrap: wrap; }
.result { border: 1px solid var(--accent); border-radius: var(--radius-sm); padding: 0.8rem; }
.result.won { border-color: var(--ok); } .result.lost { border-color: var(--danger); }
.confirm { border: 1px solid var(--warn); border-radius: var(--radius-sm); padding: 0.8rem; }
select { font: inherit; color: var(--text); background: var(--bg-2); border: 1px solid var(--line); border-radius: var(--radius-sm); padding: 0.55rem; max-width: 100%; }
.panel .field { margin-bottom: 0.3rem; }
.panel .tabs { margin-bottom: 0.2rem; }
.hint.bad { color: var(--danger); }
@media (max-width: 980px) { .board { grid-template-columns: 1fr; height: auto; } .scene { height: 60vh; min-height: 340px; } .panel { height: auto; overflow: visible; } }
</style>
