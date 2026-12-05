// The Fridge Wars studio, as a wide 2D stage. Positions are percentages of the stage (left/top/width/height) so the
// artwork, the hotspots and the characters always line up at any screen size. It only says where things are.
// The kitchen service decides every result.

export type StationId = 'host' | 'board' | 'fridge' | 'inspector' | 'chef' | 'nutritionist' | 'critic'

export interface Box { l: number; t: number; w: number; h: number }
export interface Station {
  id: StationId
  name: string
  /** the little line shown on the hover and focus label */
  verb: string
  /** the clickable area on the stage, in percent */
  box: Box
}

/** The stage is drawn on a 1600 x 576 canvas (about 2.8 : 1). */
export const STAGE_W = 1600
export const STAGE_H = 576
export const STAGE_RATIO = STAGE_W / STAGE_H

/** Height of a character as a share of the stage height, and the gap under their feet. */
export const CHAR_H = 62
export const CHAR_FOOT = 3
/** A character's width as a share of the stage width (the drawing is 300 x 440). */
export const CHAR_W = (CHAR_H / 100) * STAGE_H * (300 / 440) / STAGE_W * 100

/** Where each character stands (centre, as a percent of the stage width) in the full studio. */
export const CHAR_X = { host: 20, inspector: 37.5, chef: 54.5, nutritionist: 71.5, critic: 90 } as const
export type CastSpot = keyof typeof CHAR_X

const around = (cx: number): Box => ({ l: cx - CHAR_W / 2 - 0.6, t: 100 - CHAR_FOOT - CHAR_H - 2, w: CHAR_W + 1.2, h: CHAR_H + 4 })

export const STATIONS: Station[] = [
  { id: 'fridge', name: 'The fridge', verb: 'open the fridge and fill your pantry', box: { l: 0.5, t: 8, w: 10.5, h: 80 } },
  { id: 'host', name: 'Alex, your host', verb: 'talk to Alex', box: around(CHAR_X.host) },
  { id: 'inspector', name: 'Pantry Inspector', verb: 'meet the Pantry Inspector', box: around(CHAR_X.inspector) },
  { id: 'board', name: 'Challenge board', verb: 'read the challenge board', box: { l: 41, t: 3, w: 27, h: 27 } },
  { id: 'chef', name: 'Chef Marco', verb: 'meet Chef Marco', box: around(CHAR_X.chef) },
  { id: 'nutritionist', name: 'Dr. Olivia', verb: 'meet Dr. Olivia', box: around(CHAR_X.nutritionist) },
  { id: 'critic', name: 'Chef Gordon', verb: 'step up to the judging table', box: around(CHAR_X.critic) },
]

export const ORDER: StationId[] = STATIONS.map((s) => s.id)
export const stationById = (id: StationId): Station => STATIONS.find((s) => s.id === id)!

/** The next station to the left (-1) or right (+1) for arrow-key movement. It stops at the ends. */
export function neighbour(id: StationId, dir: 1 | -1): StationId {
  const i = ORDER.indexOf(id)
  if (i < 0) return ORDER[0]!
  return ORDER[Math.min(ORDER.length - 1, Math.max(0, i + dir))]!
}

const overlap = (a: Box, b: Box) => a.l < b.l + b.w && b.l < a.l + a.w && a.t < b.t + b.h && b.t < a.t + a.h
/** Pairs of stations whose clickable areas cover each other. It should stay empty. */
export function overlappingStations(): [StationId, StationId][] {
  const out: [StationId, StationId][] = []
  for (let i = 0; i < STATIONS.length; i++) for (let j = i + 1; j < STATIONS.length; j++) if (overlap(STATIONS[i]!.box, STATIONS[j]!.box)) out.push([STATIONS[i]!.id, STATIONS[j]!.id])
  return out
}

// ---- the six moments of the game each get their own set. Characters walk to their marks between scenes. ----
export type SceneId = 'studio' | 'fridge' | 'inspect' | 'cook' | 'judge'

/** Who is on stage in each scene, and where they stand (percent of the stage width). */
export const SPOTS: Record<SceneId, Partial<Record<CastSpot, number>>> = {
  studio: { ...CHAR_X },
  fridge: { inspector: 76.8, host: 92.4 },
  inspect: { inspector: 18, chef: 92.3 },
  cook: { host: 12, chef: 40, nutritionist: 66, critic: 90 },
  judge: { nutritionist: 11, chef: 30, critic: 80 },
}

/** Which set to show. Pure: read from where the game is, never from a result. */
export function sceneFor(phase: 'intro' | 'pantry' | 'cooking' | 'results', stage: 'inspect' | 'cook' | 'judge'): SceneId {
  if (phase === 'intro') return 'studio'
  if (phase === 'pantry') return 'fridge'
  if (phase === 'results') return 'judge'
  return stage === 'inspect' ? 'inspect' : stage === 'judge' ? 'judge' : 'cook'
}
