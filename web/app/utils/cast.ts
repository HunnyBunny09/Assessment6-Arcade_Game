// The Fridge Wars cast: who they are, how their faces change with their mood, and which mood fits the real state of the order.
// DISPLAY ONLY. A mood never changes a score or an outcome: it is read FROM the kitchen service's own data.
import { MAX_INGREDIENTS, PASS_SCORE, type KitchenJob } from './kitchen.ts'
import type { StationId } from './kitchenmap.ts'

export type CastId = 'host' | 'inspector' | 'chef' | 'nutritionist' | 'critic'
export const CAST_IDS: CastId[] = ['host', 'inspector', 'chef', 'nutritionist', 'critic']

export type Mood = 'idle' | 'talking' | 'happy' | 'surprised' | 'thinking' | 'disappointed' | 'excited' | 'judging'
export const MOODS: Mood[] = ['idle', 'talking', 'happy', 'surprised', 'thinking', 'disappointed', 'excited', 'judging']

export type Mouth = 'smile' | 'grin' | 'open' | 'o' | 'flat' | 'frown' | 'smirk'
export type Arm = 'rest' | 'up' | 'point' | 'cross' | 'chin'
export type Fx = 'none' | 'sparkle' | 'sweat' | 'dots' | 'bolt'
export type Motion = 'bob' | 'talk' | 'hop' | 'jump' | 'tilt' | 'droop' | 'bounce' | 'lean'

/** A brow is [move down in px, tilt in degrees]. A positive tilt on the LEFT brow frowns; on the RIGHT brow a negative tilt frowns. */
export interface Face {
  lid: number            // 0 wide open ... 1 shut
  arcs: boolean          // happy closed-eye arcs
  pupil: [number, number]
  browL: [number, number]
  browR: [number, number]
  mouth: Mouth
  arm: Arm
  fx: Fx
  motion: Motion
}

export interface CastInfo { id: CastId; name: string; role: string; colour: string; colourName: string }
export const CAST: Record<CastId, CastInfo> = {
  host: { id: 'host', name: 'Alex', role: 'Your host', colour: '#f2b632', colourName: 'Gold' },
  inspector: { id: 'inspector', name: 'Pantry Inspector', role: 'Checks every ingredient', colour: '#1fa59a', colourName: 'Teal' },
  chef: { id: 'chef', name: 'Chef Marco', role: 'Creates the recipe', colour: '#f2552c', colourName: 'Warm red' },
  nutritionist: { id: 'nutritionist', name: 'Dr. Olivia', role: 'Reviews the nutrition', colour: '#5cb83a', colourName: 'Fresh green' },
  critic: { id: 'critic', name: 'Chef Gordon', role: 'Judges the dish', colour: '#8c1d3a', colourName: 'Deep burgundy' },
}

const BASE: Record<Mood, Face> = {
  idle: { lid: 0, arcs: false, pupil: [0, 0], browL: [0, 0], browR: [0, 0], mouth: 'smile', arm: 'rest', fx: 'none', motion: 'bob' },
  talking: { lid: 0, arcs: false, pupil: [0, 0], browL: [-3, -4], browR: [-3, 4], mouth: 'open', arm: 'up', fx: 'none', motion: 'talk' },
  happy: { lid: 0, arcs: true, pupil: [0, 0], browL: [-6, -6], browR: [-6, 6], mouth: 'grin', arm: 'up', fx: 'sparkle', motion: 'hop' },
  surprised: { lid: 0, arcs: false, pupil: [0, 0], browL: [-14, -4], browR: [-14, 4], mouth: 'o', arm: 'up', fx: 'bolt', motion: 'jump' },
  thinking: { lid: 0.15, arcs: false, pupil: [-6, -6], browL: [-5, -10], browR: [3, 8], mouth: 'smirk', arm: 'chin', fx: 'dots', motion: 'tilt' },
  disappointed: { lid: 0.3, arcs: false, pupil: [0, 6], browL: [0, -16], browR: [0, 16], mouth: 'frown', arm: 'rest', fx: 'sweat', motion: 'droop' },
  excited: { lid: 0, arcs: false, pupil: [0, 0], browL: [-10, -4], browR: [-10, 4], mouth: 'grin', arm: 'up', fx: 'sparkle', motion: 'bounce' },
  judging: { lid: 0.42, arcs: false, pupil: [3, 0], browL: [5, 14], browR: [5, -14], mouth: 'flat', arm: 'cross', fx: 'none', motion: 'lean' },
}

// What makes each one themselves. Only the differences from BASE are listed.
const OWN: Partial<Record<CastId, Partial<Record<Mood, Partial<Face>>>>> = {
  inspector: {
    idle: { lid: 0.38, pupil: [4, 0], browL: [-7, -2], browR: [5, -12], mouth: 'flat' },
    judging: { arm: 'point', lid: 0.5, mouth: 'frown' },
    thinking: { arm: 'point', mouth: 'flat', lid: 0.35 },
    happy: { arcs: false, lid: 0.2, mouth: 'smirk', fx: 'none', arm: 'rest', motion: 'bob' },
  },
  chef: { idle: { mouth: 'grin', browL: [-2, -4], browR: [-2, 4] }, thinking: { arm: 'up' }, judging: { arm: 'up', mouth: 'smirk', lid: 0.25 } },
  nutritionist: { idle: { mouth: 'smile', pupil: [0, 1] }, judging: { arm: 'chin', mouth: 'smirk', lid: 0.2, browL: [2, 6], browR: [-4, 0] }, excited: { arm: 'up', fx: 'sparkle' } },
  critic: {
    idle: { lid: 0.3, browL: [5, 12], browR: [5, -12], mouth: 'frown', arm: 'cross' },
    happy: { arcs: false, lid: 0.2, mouth: 'smirk', browL: [3, 8], browR: [0, 0], fx: 'none', arm: 'cross', motion: 'bob' },
    talking: { browL: [4, 12], browR: [4, -12], arm: 'point' },
    disappointed: { arm: 'cross', lid: 0.45, browL: [6, 18], browR: [6, -18], mouth: 'frown', fx: 'none', motion: 'lean' },
    judging: { arm: 'point', lid: 0.5, mouth: 'frown' },
    excited: { arm: 'point', mouth: 'smirk', fx: 'none' },
  },
}

export function faceFor(who: CastId, mood: Mood): Face {
  return { ...BASE[mood], ...(OWN[who]?.[mood] ?? {}) }
}

/** The cast member behind a station, or null for the board and the fridge. */
export function castOf(id: StationId | null): CastId | null {
  return id === 'host' || id === 'inspector' || id === 'chef' || id === 'nutritionist' || id === 'critic' ? id : null
}

export interface StageState {
  phase: 'intro' | 'pantry' | 'cooking' | 'results'
  stage: 'inspect' | 'cook' | 'judge'
  /** the scripted character the player is talking to, if any */
  speaking: CastId | null
  basket: number
  job: KitchenJob | null
  scoreShown: boolean
}

/** Who feels what right now. Every branch reads the service's own data (lists, rounds, status, score). */
export function castMoods(s: StageState): Record<CastId, Mood> {
  const m: Record<CastId, Mood> = { host: 'idle', inspector: 'idle', chef: 'idle', nutritionist: 'idle', critic: 'idle' }
  const j = s.job
  if (s.phase === 'intro') {
    m.host = 'happy'
  } else if (s.phase === 'pantry') {
    m.host = 'happy'
    m.chef = s.basket > 0 ? 'excited' : 'idle'
    m.inspector = s.basket >= MAX_INGREDIENTS ? 'surprised' : s.basket > 0 ? 'thinking' : 'idle'
  } else if (s.phase === 'cooking' && j) {
    const reviewed = j.progress.some((l) => /nutritionist has reviewed/i.test(l))
    const last = j.rounds[j.rounds.length - 1]
    if (s.stage === 'inspect') {
      m.inspector = 'thinking'
    } else if (s.stage === 'judge') {
      m.critic = 'judging'; m.chef = 'surprised'; m.nutritionist = 'thinking'
    } else {
      m.inspector = j.rejected.length || j.setAside.length ? 'judging' : 'happy'
      m.chef = 'excited'
      m.nutritionist = reviewed ? 'happy' : 'thinking'
      if (last && last.score !== null && last.score < PASS_SCORE) m.critic = 'disappointed'
    }
  } else if (s.phase === 'results' && j) {
    if (!s.scoreShown) {
      m.critic = 'judging'; m.chef = 'surprised'; m.nutritionist = 'thinking'
    } else if (j.status === 'served' && j.dish) {
      const great = j.dish.score >= 9
      m.critic = 'happy'; m.chef = great ? 'excited' : 'happy'; m.nutritionist = 'happy'; m.inspector = great ? 'happy' : 'idle'; m.host = great ? 'excited' : 'happy'
    } else {
      m.critic = 'disappointed'; m.chef = 'disappointed'; m.nutritionist = 'surprised'; m.inspector = 'judging'; m.host = 'disappointed'
    }
  }
  if (s.speaking) m[s.speaking] = 'talking'
  return m
}
