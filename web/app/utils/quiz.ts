// Quiz Showdown helpers. DISPLAY ONLY: the quiz service (Python) owns the timer, the answer key, who is right,
// the points and the winner. Nothing here changes an outcome or reveals a key.

/** Mirrors quiz/rules.py TOPIC_PATTERN so the page can warn early. The server checks again. */
const TOPIC_PATTERN = /^[A-Za-z0-9][A-Za-z0-9 &'-]{1,39}$/
export const TOPIC_IDEAS = ['Space', 'World history', 'Science', 'Geography', 'Movies', 'Food & cooking']

export function cleanTopic(typed: string): string { return typed.replace(/\s+/g, ' ').trim() }
export function topicProblem(typed: string): string {
  const t = cleanTopic(typed)
  if (!t) return 'Choose a topic for the show.'
  if (!TOPIC_PATTERN.test(t)) return "Use 2 to 40 letters, numbers, spaces, & ' or -, such as 'Space' or 'World history'."
  return ''
}

export type Player = 'you' | 'rookie' | 'professor' | 'joker'
export const PLAYERS: Player[] = ['you', 'rookie', 'professor', 'joker']
export const CONTESTANTS: Exclude<Player, 'you'>[] = ['rookie', 'professor', 'joker']
export const NAMES: Record<Player, string> = { you: 'You', rookie: 'Rookie', professor: 'Professor', joker: 'Joker' }
export const LETTERS = ['A', 'B', 'C', 'D']

export interface Score { player: Player; points: number }
export interface RoundResult {
  round: number; question: string; options: string[]; rightOption: number | null
  picks: Partial<Record<Player, number | null>>; reasons: Partial<Record<Player, string>>
  host: string; status: 'scored' | 'skipped' | 'disputed'
}
export interface QuizGame {
  id: string; topic: string; round: number; rounds: number; open: boolean; finished: boolean
  question: { question: string; options: string[] } | null
  secondsLeft: number | null; answered: boolean | null
  scoreboard: Score[]; results: RoundResult[]
}

const isObj = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null
const str = (v: unknown, max = 400) => (typeof v === 'string' ? v.slice(0, max) : '')
const int = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? Math.trunc(v) : 0)
const isPlayer = (v: unknown): v is Player => typeof v === 'string' && (PLAYERS as string[]).includes(v)

function resultFrom(raw: unknown): RoundResult | null {
  if (!isObj(raw)) return null
  const picks: RoundResult['picks'] = {}
  const reasons: RoundResult['reasons'] = {}
  if (isObj(raw.picks)) for (const [k, v] of Object.entries(raw.picks)) if (isPlayer(k)) picks[k] = typeof v === 'number' ? int(v) : null
  if (isObj(raw.reasons)) for (const [k, v] of Object.entries(raw.reasons)) if (isPlayer(k)) reasons[k] = str(v, 220)
  const status = raw.status === 'skipped' || raw.status === 'disputed' ? raw.status : 'scored'
  return {
    round: int(raw.round), question: str(raw.question), options: (Array.isArray(raw.options) ? raw.options : []).slice(0, 4).map((o) => str(o, 200)),
    rightOption: typeof raw.right_option === 'number' ? int(raw.right_option) : null, picks, reasons, host: str(raw.host, 320), status,
  }
}

/** Read the service's reply defensively. Returns null when it is not a game. */
export function parseGame(data: unknown): QuizGame | null {
  if (!isObj(data) || typeof data.id !== 'string' || !/^[0-9a-f]{32}$/.test(data.id)) return null
  const q = isObj(data.question) && Array.isArray(data.question.options)
    ? { question: str(data.question.question, 500), options: data.question.options.slice(0, 4).map((o) => str(o, 200)) } : null
  return {
    id: data.id, topic: str(data.topic, 60), round: int(data.round), rounds: int(data.rounds), open: data.open === true, finished: data.finished === true,
    question: data.open === true ? q : null, secondsLeft: typeof data.seconds_left === 'number' ? Math.max(0, int(data.seconds_left)) : null,
    answered: typeof data.answered === 'boolean' ? data.answered : null,
    scoreboard: (Array.isArray(data.scoreboard) ? data.scoreboard : []).filter(isObj).filter((r) => isPlayer(r.player)).map((r) => ({ player: r.player as Player, points: int(r.points) })),
    results: (Array.isArray(data.results) ? data.results : []).map(resultFrom).filter((r): r is RoundResult => r !== null).slice(0, 20),
  }
}

export const pointsOf = (g: QuizGame, p: Player) => g.scoreboard.find((s) => s.player === p)?.points ?? 0

/** Standings with shared places for ties (the service already sorts by points). */
export function standings(board: Score[]): (Score & { place: number })[] {
  const sorted = [...board].sort((a, b) => b.points - a.points)
  return sorted.map((s) => ({ ...s, place: sorted.findIndex((x) => x.points === s.points) + 1 }))
}

/** Everyone on the top score (more than one means a tie). Empty before anyone plays. */
export function winners(board: Score[]): Player[] {
  if (!board.length) return []
  const top = Math.max(...board.map((s) => s.points))
  return board.filter((s) => s.points === top).map((s) => s.player)
}

/** Points gained in the latest round: this board minus the board before it. */
export function gains(before: Score[] | null, now: Score[]): Partial<Record<Player, number>> {
  const out: Partial<Record<Player, number>> = {}
  for (const s of now) out[s.player] = s.points - (before?.find((b) => b.player === s.player)?.points ?? 0)
  return out
}

export type Mood = 'neutral' | 'right' | 'wrong'
/** A contestant's face for the round that just ended, from what the service said they picked. */
export function moodOf(result: RoundResult | null, p: Player): Mood {
  if (!result || result.status === 'skipped' || result.rightOption === null) return 'neutral'
  const pick = result.picks[p]
  if (pick === undefined || pick === null) return 'neutral'
  return pick === result.rightOption ? 'right' : 'wrong'
}

/** Seconds left now, counting down from the last number the service gave us. The service stays the authority. */
export function remaining(anchorSeconds: number, anchoredAt: number, now: number): number {
  return Math.max(0, anchorSeconds - Math.floor((now - anchoredAt) / 1000))
}

export type TimeState = 'calm' | 'low' | 'critical' | 'up'
export function timeState(seconds: number): TimeState { return seconds <= 0 ? 'up' : seconds <= 5 ? 'critical' : seconds <= 10 ? 'low' : 'calm' }
