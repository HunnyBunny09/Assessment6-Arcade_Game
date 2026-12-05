import type { GameSlug } from './games.ts'

// What the gateway sends for GET /leaderboard/<game> (see gateway/results.py). Display only: ranking is done there.
export interface BoardRow { rank: number; username: string; game_id: string; first: number; second: number }
export interface Board { rule: string; top: BoardRow[]; you: BoardRow | null }

/** Column titles and the field names the gateway uses for each game's two numbers. */
export const BOARD_COLUMNS: Record<GameSlug, { fields: [string, string]; labels: [string, string]; unit: string }> = {
  mystery: { fields: ['cases_solved', 'questions_used'], labels: ['Cases solved', 'Questions used'], unit: 'cases' },
  kitchen: { fields: ['total_score', 'redos'], labels: ['Total score', 'Redos'], unit: 'points' },
  quiz: { fields: ['total_points', 'games_finished'], labels: ['Total points', 'Games finished'], unit: 'points' },
}

const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : 0)
const text = (v: unknown, max: number) => (typeof v === 'string' ? v.slice(0, max) : '')

function rowFrom(game: GameSlug, raw: unknown): BoardRow | null {
  if (typeof raw !== 'object' || raw === null) return null
  const r = raw as Record<string, unknown>
  const [a, b] = BOARD_COLUMNS[game].fields
  const username = text(r.username, 40)
  if (!username) return null
  return { rank: num(r.rank), username, game_id: text(r.game_id, 40), first: num(r[a!]), second: num(r[b!]) }
}

/** Turn the server's reply into rows the page can show. Anything odd is dropped, never trusted. */
export function parseBoard(game: GameSlug, data: unknown): Board {
  const d = typeof data === 'object' && data !== null ? (data as Record<string, unknown>) : {}
  const top = Array.isArray(d.top) ? d.top.map((r) => rowFrom(game, r)).filter((r): r is BoardRow => r !== null) : []
  return { rule: text(d.rule, 300), top: top.slice(0, 10), you: rowFrom(game, d.you) }
}

/** True when the signed-in player is ranked but not in the shown top 10. */
export function youOutsideTop(board: Board): boolean {
  return board.you !== null && !board.top.some((r) => r.game_id === board.you!.game_id)
}

export function medal(rank: number): string {
  return rank === 1 ? '🥇' : rank === 2 ? '🥈' : rank === 3 ? '🥉' : ''
}
