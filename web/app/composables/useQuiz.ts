import { apiCall } from '~/composables/useApi'
import { describeProblem } from '~/utils/problems'
import { parseGame, remaining, type QuizGame, type Score } from '~/utils/quiz'

const BASE = '/api/games/quiz/games'
const RESYNC_MS = 10_000 // the action limit is 30 a minute, so this stays well under it
const UP_POLL_MS = 2_500

/** The Quiz Showdown screen's state. The service owns time, answers, points and the winner. */
export function useQuiz() {
  // Only the game id, so a refresh can pick the game back up. Not a secret: the service checks the game is yours.
  const saved = useCookie<string | null>('quiz_game', { sameSite: 'strict', maxAge: 60 * 60 * 2, path: '/' })
  const game = ref<QuizGame | null>(null)
  const before = ref<Score[] | null>(null) // the board before the latest round, to show points gained
  const busy = ref<'' | 'starting' | 'answering' | 'next'>('')
  const error = ref('')
  const picked = ref<number | null>(null)
  const seconds = ref<number | null>(null)
  const total = ref(30) // the biggest number the service gave for this round, so the ring has a full size
  let anchor = { s: 0, at: 0 }
  let tick: ReturnType<typeof setInterval> | undefined
  let sync: ReturnType<typeof setTimeout> | undefined
  let gone = false

  function clearTimers() { clearInterval(tick); clearTimeout(sync); tick = undefined; sync = undefined }

  function apply(next: QuizGame) {
    const prev = game.value
    // points gained this round = this board minus the board we showed before the round closed
    if (prev?.id === next.id && prev.scoreboard && next.results.length > (prev.results?.length ?? 0)) before.value = prev.scoreboard
    game.value = next
    saved.value = next.id
    if (next.open && next.secondsLeft !== null) {
      anchor = { s: next.secondsLeft, at: Date.now() }
      seconds.value = next.secondsLeft
      if (!prev || prev.round !== next.round || !prev.open) { total.value = Math.max(next.secondsLeft, 1); picked.value = null }
      startClock()
    } else { clearTimers(); seconds.value = null }
  }

  async function fetchGame(): Promise<boolean> {
    if (!game.value) return false
    const r = await apiCall<unknown>(`${BASE}/${game.value.id}`)
    if (gone) return false
    if (!r.ok) {
      if (r.problem.status === 404) { saved.value = null; game.value = null; error.value = 'That game is gone. Start a new one.' }
      return false // a busy or slow moment: keep counting down locally; the service still decides
    }
    const parsed = parseGame(r.data)
    if (parsed) apply(parsed)
    return !!parsed
  }

  function startClock() {
    clearTimers()
    tick = setInterval(() => { seconds.value = remaining(anchor.s, anchor.at, Date.now()) }, 250)
    const loop = async () => {
      if (gone || !game.value?.open || busy.value === 'answering') { sync = setTimeout(loop, 1000); return }
      await fetchGame()
      if (game.value?.open) sync = setTimeout(loop, (seconds.value ?? 1) <= 0 ? UP_POLL_MS : RESYNC_MS)
    }
    sync = setTimeout(loop, RESYNC_MS)
  }

  async function open() {
    gone = false
    const id = saved.value
    if (!id) return false
    game.value = { id } as QuizGame // placeholder so fetchGame knows the id
    const ok = await fetchGame()
    if (!ok) { game.value = null; saved.value = null }
    return ok
  }

  async function start(topic: string) {
    if (busy.value) return
    busy.value = 'starting'; error.value = ''
    const r = await apiCall<unknown>(BASE, 'POST', { topic })
    busy.value = ''
    if (!r.ok) { error.value = describeProblem(r.problem); return }
    const parsed = parseGame(r.data)
    if (!parsed) { error.value = 'The studio sent an answer this page could not read. Please try again.'; return }
    game.value = null; before.value = null
    apply(parsed)
  }

  /** Lock in the chosen answer. The service accepts or refuses it (time, duplicates). */
  async function lock() {
    if (busy.value || !game.value?.open || picked.value === null) return
    busy.value = 'answering'; error.value = ''
    const r = await apiCall<unknown>(`${BASE}/${game.value.id}/answer`, 'POST', { choice: picked.value })
    busy.value = ''
    if (!r.ok) {
      error.value = describeProblem(r.problem)
      if (r.problem.status === 409) await fetchGame() // time up or already answered: show what the service says now
      return
    }
    const parsed = parseGame(r.data)
    if (parsed) apply(parsed)
  }

  async function next() {
    if (busy.value || !game.value || game.value.open || game.value.finished) return
    busy.value = 'next'; error.value = ''
    const r = await apiCall<unknown>(`${BASE}/${game.value.id}/next`, 'POST', {})
    busy.value = ''
    if (!r.ok) { error.value = describeProblem(r.problem); return }
    const parsed = parseGame(r.data)
    if (parsed) apply(parsed)
  }

  function leave() { clearTimers(); saved.value = null; game.value = null; before.value = null; error.value = ''; picked.value = null }
  onBeforeUnmount(() => { gone = true; clearTimers() })

  return { game, before, busy, error, picked, seconds, total, open, start, lock, next, leave }
}
