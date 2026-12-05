// The Quiz Showdown studio as a wide 2D stage. Positions are percentages of the stage (left/top/width/height) so the
// artwork, the hotspots, the answer podiums and the characters always line up at any screen size. It only says WHERE
// things are. The quiz service decides time, answers, points and the winner.
import type { QCastId } from './qcast.ts'

export interface Box { l: number; t: number; w: number; h: number }

/** The stage is drawn on a 1600 x 576 canvas (about 2.8 : 1). */
export const STAGE_W = 1600
export const STAGE_H = 576
export const STAGE_RATIO = STAGE_W / STAGE_H
export const CHAR_FOOT = 3
/** Character heights as a share of the stage height. The drawing is 300 x 440. */
export const CHAR_H: Record<QCastId, number> = { host: 62, rookie: 52, professor: 52, joker: 52 }
export const charW = (id: QCastId) => (CHAR_H[id] / 100) * STAGE_H * (300 / 440) / STAGE_W * 100
/** Where each character stands (centre, percent of the stage width). */
export const CHAR_X: Record<QCastId, number> = { host: 9.5, rookie: 68.3, professor: 81.2, joker: 93.6 }

export type SpotId = 'host' | 'board' | 'scoreboard' | 'rookie' | 'professor' | 'joker'
export interface Spot { id: SpotId; name: string; verb: string; box: Box }
const body = (id: QCastId, over = 0): Box => ({ l: CHAR_X[id] - charW(id) / 2 + over, t: 100 - CHAR_FOOT - CHAR_H[id] - 2, w: charW(id) - over * 2, h: CHAR_H[id] + 4 })

export const SPOTS: Spot[] = [
  { id: 'host', name: 'Max Spotlight, your host', verb: 'talk to the host', box: { l: 1.5, t: 34, w: 16, h: 65 } },
  { id: 'board', name: 'Question board', verb: 'study the question', box: { l: 21, t: 3, w: 41.5, h: 38 } },
  { id: 'scoreboard', name: 'Scoreboard', verb: 'see the standings', box: { l: 64.5, t: 3, w: 34.5, h: 31 } },
  { id: 'rookie', name: 'Rookie', verb: 'meet Rookie', box: body('rookie', 0.3) },
  { id: 'professor', name: 'Professor', verb: 'meet the Professor', box: body('professor', 0.3) },
  { id: 'joker', name: 'Joker', verb: 'meet Joker', box: body('joker', 0.2) },
]
export const spotById = (id: SpotId): Spot => SPOTS.find((s) => s.id === id)!
export const ORDER: SpotId[] = ['host', 'board', 'scoreboard', 'rookie', 'professor', 'joker']
export function neighbour(id: SpotId, dir: 1 | -1): SpotId {
  const i = ORDER.indexOf(id)
  if (i < 0) return ORDER[0]!
  return ORDER[Math.min(ORDER.length - 1, Math.max(0, i + dir))]!
}

/** The four answer podiums. Index n is EXACTLY the option number the service uses (0 to 3). */
export const PAD_COUNT = 4
export const PADS: Box[] = [25.5, 35.8, 46.1, 56.4].map((cx) => ({ l: cx - 4.8, t: 49, w: 9.6, h: 30 }))
/** Where your token waits before you place it. */
export const TOKEN_HOME: Box = { l: 32.7, t: 83, w: 16.5, h: 14.5 }
export const TOKEN_SIZE = { w: 4.6, h: 12.8 }
/** The token's top-left corner when it rests on an answer podium (or at home when none is picked). */
export function tokenSpot(pick: number | null): { l: number; t: number } {
  if (pick === null || pick < 0 || pick >= PAD_COUNT) return { l: TOKEN_HOME.l + (TOKEN_HOME.w - TOKEN_SIZE.w) / 2, t: TOKEN_HOME.t + 1.5 }
  const p = PADS[pick]!
  return { l: p.l + (p.w - TOKEN_SIZE.w) / 2, t: p.t + p.h - TOKEN_SIZE.h * 0.6 }
}
/** Which podium a point (in percent of the stage) is over, or null. */
export function padAt(xPct: number, yPct: number): number | null {
  const i = PADS.findIndex((p) => xPct >= p.l && xPct <= p.l + p.w && yPct >= p.t - 4 && yPct <= p.t + p.h + 4)
  return i < 0 ? null : i
}
/** Keyboard: a/b/c/d or 1/2/3/4 picks that podium; the arrows step left/right. Returns the new pick or undefined. */
export function padForKey(key: string, current: number | null): number | undefined {
  const k = key.toLowerCase()
  const at = 'abcd'.indexOf(k)
  if (k.length === 1 && at >= 0) return at
  if (k.length === 1 && k >= '1' && k <= '4') return Number(k) - 1
  if (key === 'ArrowRight') return Math.min(PAD_COUNT - 1, (current ?? -1) + 1)
  if (key === 'ArrowLeft') return Math.max(0, (current ?? PAD_COUNT) - 1)
  return undefined
}

const overlap = (a: Box, b: Box) => a.l < b.l + b.w && b.l < a.l + a.w && a.t < b.t + b.h && b.t < a.t + a.h
/** Every pair of clickable areas that cover each other. It should stay empty. */
export function overlaps(): string[] {
  const all: [string, Box][] = [...SPOTS.map((s) => [s.id, s.box] as [string, Box]), ...PADS.map((p, i) => [`pad${i}`, p] as [string, Box]), ['home', TOKEN_HOME]]
  const out: string[] = []
  for (let i = 0; i < all.length; i++) for (let j = i + 1; j < all.length; j++) if (overlap(all[i]![1], all[j]![1])) out.push(`${all[i]![0]}/${all[j]![0]}`)
  return out
}

/** The five rounds of the show. Only the look changes: the questions, rules and scoring are the service's. */
export interface RoundTheme { id: string; name: string; tagline: string; sky: string; wall: string; floor: string; accent: string; beam: string; motif: 'mystery' | 'logic' | 'observation' | 'pressure' | 'showdown' }
export const THEMES: RoundTheme[] = [
  { id: 'mystery', name: 'Mystery Stage', tagline: 'Fog, shadows and one spotlight.', sky: '#14082e', wall: '#2a1457', floor: '#1a0d3a', accent: '#b78bff', beam: '#d8c2ff', motif: 'mystery' },
  { id: 'logic', name: 'Logic Stage', tagline: 'Clean lines. Think it through.', sky: '#06182b', wall: '#0c3350', floor: '#071f33', accent: '#3de2ff', beam: '#a8f1ff', motif: 'logic' },
  { id: 'observation', name: 'Observation Stage', tagline: 'Read closely. Details matter.', sky: '#062418', wall: '#0d4a33', floor: '#07301f', accent: '#5af0a8', beam: '#b6ffd9', motif: 'observation' },
  { id: 'pressure', name: 'Pressure Stage', tagline: 'The heat is on.', sky: '#2b0a0a', wall: '#5a1616', floor: '#330c0c', accent: '#ff7a59', beam: '#ffc2b0', motif: 'pressure' },
  { id: 'showdown', name: 'Final Showdown', tagline: 'Everything is on the line.', sky: '#2b2106', wall: '#5a4510', floor: '#33270a', accent: '#ffd84d', beam: '#fff0a8', motif: 'showdown' },
]
/** The look for a round number. With fewer or more rounds than five the show still ends on the Final Showdown. */
export function themeFor(round: number, rounds: number): RoundTheme {
  if (rounds > 0 && round >= rounds) return THEMES[THEMES.length - 1]!
  return THEMES[Math.min(THEMES.length - 2, Math.max(0, round - 1))]!
}
