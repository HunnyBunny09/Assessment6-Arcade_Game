// The shape the mystery game returns (mystery/games.py describe). The game decides everything; this only reads it.
export interface Named { id: string; name: string }
export interface Suspect extends Named { role: string }
export interface Line { who: string; text: string }
export interface Pending { question: string; suspect: string; weapon: string }

export interface MysteryGame {
  id: string
  title: string
  intro: string
  status: 'playing' | 'won' | 'lost'
  questions_used: number
  questions_left: number
  max_question_length: number
  history: Line[]
  clues: { id: string; text: string }[]
  searched: string[]
  suspects: Suspect[]
  rooms: Named[]
  weapons: Named[]
  confirm: Pending | null
}

export const GAME_ID = /^[0-9a-f]{32}$/

const isList = (value: unknown): value is unknown[] => Array.isArray(value)

export function asGame(data: unknown): MysteryGame | null {
  if (typeof data !== 'object' || data === null) return null
  const g = data as Record<string, unknown>
  if (typeof g.id !== 'string' || !GAME_ID.test(g.id)) return null
  if (g.status !== 'playing' && g.status !== 'won' && g.status !== 'lost') return null
  for (const key of ['history', 'clues', 'searched', 'suspects', 'rooms', 'weapons']) if (!isList(g[key])) return null
  if (typeof g.questions_left !== 'number' || typeof g.questions_used !== 'number') return null
  return data as MysteryGame
}

export function speakerLabel(who: string): string {
  if (who === 'player' || who === 'you') return 'You'
  if (who === 'narrator') return 'Narrator'
  if (who === 'verdict') return 'Verdict'
  if (who === 'clue') return 'Clue'
  if (who === 'files') return 'Case files'
  return who
}

// One colour per suspect, used by the 3D figures, the log badges and the mini-map so each person is easy to tell apart.
export const SUSPECT_COLORS = ['#c0344d', '#e0a458', '#8aa0b8', '#6bbf8a', '#b58cd6']
export const KIND_COLORS = { you: '#36d6ff', narrator: '#9a8fc0', clue: '#ffd24a', files: '#5fd0c0', verdict: '#ff9a5c' } as const

export type LineKind = 'you' | 'narrator' | 'clue' | 'files' | 'verdict' | 'suspect'
export function lineKind(who: string): LineKind {
  if (who === 'you' || who === 'player') return 'you'
  if (who === 'narrator' || who === 'clue' || who === 'files' || who === 'verdict') return who
  return 'suspect'
}

export function badgeColor(game: Pick<MysteryGame, 'suspects'>, who: string): string {
  const kind = lineKind(who)
  if (kind !== 'suspect') return KIND_COLORS[kind]
  const index = game.suspects.findIndex((s) => s.name === who)
  return SUSPECT_COLORS[index < 0 ? 0 : index % SUSPECT_COLORS.length]!
}

/** Suspects the player has already questioned: their answers appear in the log under their name. */
export function askedSuspectIds(game: Pick<MysteryGame, 'history' | 'suspects'>): Set<string> {
  const names = new Set(game.history.map((line) => line.who))
  return new Set(game.suspects.filter((s) => names.has(s.name)).map((s) => s.id))
}
