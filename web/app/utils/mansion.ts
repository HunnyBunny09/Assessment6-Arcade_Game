// Blackthorn Manor: the floor plan for the 3D scene. It matches mystery/data/case.json:
// room 1 Study, room 2 Library, room 3 Conservatory, room 4 Kitchen (in that order), five suspects, and a hallway.
// The game decides everything that matters; this file only says where things stand.
import { PLAYER_RADIUS, isFree, lineBlocked, type Box, type Layout, type Point } from './walk.ts'

export interface Prop { name: string; box: Box; h: number; color: string; glow?: string; /** only blocks walking: a detailed model is drawn there instead of this plain box */ hidden?: boolean }

const T = 0.1
const across = (x1: number, x2: number, z: number): Box => ({ x1, x2, z1: z - T, z2: z + T })
const down = (x: number, z1: number, z2: number): Box => ({ x1: x - T, x2: x + T, z1, z2 })

export const BOUNDS: Box = { x1: -7, x2: 7, z1: -5, z2: 5 }
export const WALL_HEIGHT = 1.7

// Doors are the 1.4-wide gaps at x = -4 and x = 4, between each room and the hallway.
export const WALLS: Box[] = [
  across(-7, -4.7, -1.5), across(-3.3, -1.5, -1.5), across(1.5, 3.3, -1.5), across(4.7, 7, -1.5),
  across(-7, -4.7, 1.5), across(-3.3, -1.5, 1.5), across(1.5, 3.3, 1.5), across(4.7, 7, 1.5),
  down(-1.5, -5, -1.5), down(-1.5, 1.5, 5), down(1.5, -5, -1.5), down(1.5, 1.5, 5),
]

export const FURNITURE: Prop[] = [
  { name: 'desk', box: { x1: -5.0, x2: -3.4, z1: -4.9, z2: -4.1 }, h: 0.8, color: '#8a5a32' },
  { name: 'hearth', box: { x1: -7, x2: -6.4, z1: -3.8, z2: -2.4 }, h: 1.3, color: '#6b6470', glow: '#ff7a2e' },
  { name: 'covered body', box: { x1: -6.3, x2: -4.9, z1: -3.4, z2: -2.9 }, h: 0.15, color: '#d8d2c8' },
  { name: 'bookshelf', box: { x1: 3.3, x2: 5.9, z1: -5, z2: -4.5 }, h: 1.6, color: '#7a4a2a' },
  { name: 'reading table', box: { x1: 2.2, x2: 3.2, z1: -3.4, z2: -2.6 }, h: 0.7, color: '#9a6a40' },
  { name: 'planter', box: { x1: -6.6, x2: -5.4, z1: 3.8, z2: 4.7 }, h: 0.6, color: '#6b4630' },
  { name: 'fern bed', box: { x1: -3.2, x2: -2.2, z1: 2.3, z2: 3.1 }, h: 0.5, color: '#4f9a5c' },
  { name: 'dresser', box: { x1: 4.2, x2: 6.4, z1: 4.4, z2: 5 }, h: 1.1, color: '#b09a7e' },
  { name: 'prep table', box: { x1: 2.4, x2: 3.6, z1: 2.8, z2: 3.8 }, h: 0.8, color: '#c0ae92' },
  { name: 'card table', box: { x1: -6.1, x2: -5.3, z1: -0.3, z2: 0.3 }, h: 0.7, color: '#2f7a52' },
  { name: 'study side table', box: { x1: -2.5, x2: -2.0, z1: -2.2, z2: -1.7 }, h: 0.6, color: '#8a5a32' },
  { name: 'library side table', box: { x1: 6.3, x2: 6.8, z1: -2.4, z2: -1.9 }, h: 0.6, color: '#9a6a40' },
  { name: 'palm pot', box: { x1: -3.0, x2: -2.5, z1: 4.2, z2: 4.7 }, h: 0.5, color: '#6b4630' },
  { name: 'library east shelf', box: { x1: 6.55, x2: 7, z1: -4.3, z2: -2.7 }, h: 1.6, color: '#7a4a2a' },
  { name: 'study armchair', box: { x1: -6.5, x2: -5.7, z1: -2.2, z2: -1.7 }, h: 0.8, color: '#7a2f3d' },
  { name: 'kitchen stove', box: { x1: 5.4, x2: 6.4, z1: 1.6, z2: 2.2 }, h: 1.0, color: '#3a3a42', glow: '#ff6a2e' },
  { name: 'grand staircase', box: { x1: -1.4, x2: 1.4, z1: 2.2, z2: 5 }, h: 1.4, color: '#4a2f22', hidden: true },
  { name: 'grandfather clock', box: { x1: -1.38, x2: -1.0, z1: 1.6, z2: 2.0 }, h: 2.1, color: '#4a2f22', hidden: true },
  { name: 'hall console north', box: { x1: 1.8, x2: 3.0, z1: -1.38, z2: -1.02 }, h: 0.8, color: '#4a2f22', hidden: true },
  { name: 'hall console south', box: { x1: -3.0, x2: -1.8, z1: 1.02, z2: 1.38 }, h: 0.8, color: '#4a2f22', hidden: true },
  { name: 'case files desk', box: { x1: -0.9, x2: 0.9, z1: -4.4, z2: -3.6 }, h: 0.85, color: '#7e5632' },
]

export const ROOM_BOXES: Box[] = [
  { x1: -7, x2: -1.5, z1: -5, z2: -1.5 },
  { x1: 1.5, x2: 7, z1: -5, z2: -1.5 },
  { x1: -7, x2: -1.5, z1: 1.5, z2: 5 },
  { x1: 1.5, x2: 7, z1: 1.5, z2: 5 },
]
export const ROOM_FLOOR = ['#7a5640', '#6a4a3c', '#4b7d62', '#9a8a78']
export const HALL_BOXES: Box[] = [
  { x1: -7, x2: 7, z1: -1.5, z2: 1.5 },
  { x1: -1.5, x2: 1.5, z1: -5, z2: -1.5 },
  { x1: -1.5, x2: 1.5, z1: 1.5, z2: 5 },
]
export const HALL_FLOOR = '#5a5068'

/** Where each suspect stands, in the order of case.json: Margaret, Victor, Agnes, Crane, Rosalind. */
export const SUSPECT_SPOTS: Point[] = [
  { x: -6.1, z: 0.9 }, { x: 5.8, z: 0.3 }, { x: 6.2, z: 2.6 }, { x: -5.1, z: -0.9 }, { x: 5.8, z: -3.6 },
]
const SUSPECT_BOXES: Box[] = SUSPECT_SPOTS.map((p) => ({ x1: p.x - 0.3, x2: p.x + 0.3, z1: p.z - 0.3, z2: p.z + 0.3 }))

export interface Hotspot { x: number; z: number; stand: Point; what: string }
/** One search spot per room, in room order: desk papers, bookshelf, potting soil, dresser. */
export const ROOM_HOTSPOTS: Hotspot[] = [
  { x: -4.2, z: -4.5, stand: { x: -4.2, z: -3.5 }, what: 'the desk' },
  { x: 4.6, z: -4.7, stand: { x: 4.6, z: -3.6 }, what: 'the bookshelf' },
  { x: -6.0, z: 4.25, stand: { x: -6.0, z: 3.2 }, what: 'the planter' },
  { x: 5.3, z: 4.7, stand: { x: 5.3, z: 3.6 }, what: 'the dresser' },
]
export const FILES_SPOT: Hotspot = { x: 0, z: -4.0, stand: { x: 0, z: -3.0 }, what: 'the case files' }
export const SPAWN: Point = { x: 0, z: 0.4 }

export const LAYOUT: Layout = {
  bounds: BOUNDS,
  solids: [...WALLS, ...FURNITURE.map((p) => p.box), ...SUSPECT_BOXES],
}

export type TargetKind = 'suspect' | 'room' | 'files'
/** What the page and the scene tell each other about: a suspect or room by its game id, or the case files. */
export interface SceneTarget { kind: TargetKind; id: string }
export interface Near { kind: TargetKind; index: number; distance: number }

const SUSPECT_REACH = 2.1
const HOTSPOT_REACH = 1.9

function spotOf(kind: TargetKind, index: number): { at: Point; reach: number } | null {
  if (kind === 'suspect') { const at = SUSPECT_SPOTS[index]; return at ? { at, reach: SUSPECT_REACH } : null }
  if (kind === 'room') { const at = ROOM_HOTSPOTS[index]; return at ? { at: { x: at.x, z: at.z }, reach: HOTSPOT_REACH } : null }
  return { at: { x: FILES_SPOT.x, z: FILES_SPOT.z }, reach: HOTSPOT_REACH }
}

/** How far a particular target is, if it can be used from here (close enough, and no wall in between). */
export function reachOf(p: Point, kind: TargetKind, index: number): Near | null {
  const spot = spotOf(kind, index)
  if (!spot) return null
  const distance = Math.hypot(spot.at.x - p.x, spot.at.z - p.z)
  if (distance > spot.reach || lineBlocked(WALLS, p, spot.at)) return null
  return { kind, index, distance }
}

/** The closest thing the detective can talk to or search from here (no reaching through walls). */
export function nearestTarget(p: Point): Near | null {
  let best: Near | null = null
  const consider = (kind: TargetKind, index: number) => {
    const found = reachOf(p, kind, index)
    if (found && (!best || found.distance < best.distance)) best = found
  }
  SUSPECT_SPOTS.forEach((_, i) => consider('suspect', i))
  ROOM_HOTSPOTS.forEach((_, i) => consider('room', i))
  consider('files', 0)
  return best
}

export function standPoint(kind: TargetKind, index: number): Point | null {
  if (kind === 'room') return ROOM_HOTSPOTS[index]?.stand ?? null
  if (kind === 'files') return FILES_SPOT.stand
  const spot = SUSPECT_SPOTS[index]
  if (!spot) return null
  // a place beside the suspect, on the side nearest the hallway
  for (const dx of [0, -1.2, 1.2]) for (const dz of [1.2, -1.2]) {
    if (isFree(LAYOUT, spot.x + dx, spot.z + dz, PLAYER_RADIUS)) return { x: spot.x + dx, z: spot.z + dz }
  }
  return null
}

export function focusPoint(kind: TargetKind, index: number): Point | null {
  if (kind === 'suspect') return SUSPECT_SPOTS[index] ?? null
  if (kind === 'room') { const h = ROOM_HOTSPOTS[index]; return h ? { x: h.x, z: h.z } : null }
  return { x: FILES_SPOT.x, z: FILES_SPOT.z }
}

/** Which room (0 Study, 1 Library, 2 Conservatory, 3 Kitchen) the point is in, or -1 in the hallway. */
export function roomIndexAt(p: Point): number {
  return ROOM_BOXES.findIndex((b) => p.x > b.x1 && p.x < b.x2 && p.z > b.z1 && p.z < b.z2)
}

/** The middle of the room you are standing in, so the camera can lean towards it. null in the hallway. */
export function roomCenter(p: Point): Point | null {
  const b = ROOM_BOXES[roomIndexAt(p)]
  return b ? { x: (b.x1 + b.x2) / 2, z: (b.z1 + b.z2) / 2 } : null
}
