// The Quiz Showdown cast: who they are, how their faces change with their mood, and which mood fits the REAL state of the game.
// DISPLAY ONLY. A mood never changes a score, a pick or an outcome: it is read FROM the quiz service's own data.
// The four characters are the host plus the three existing contestants. There is no new backend agent.
import type { RoundResult, Score } from './quiz.ts'
import { moodOf, timeState, winners as topScorers } from './quiz.ts'
import type { Arm, Face as BaseFace, Fx as BaseFx, Motion as BaseMotion, Mouth as BaseMouth } from './cast.ts'

export type QCastId = 'host' | 'rookie' | 'professor' | 'joker'
export const QCAST_IDS: QCastId[] = ['host', 'rookie', 'professor', 'joker']
export const CONTESTANT_IDS: Exclude<QCastId, 'host'>[] = ['rookie', 'professor', 'joker']

export type QMood = 'idle' | 'talking' | 'thinking' | 'confused' | 'surprised' | 'excited' | 'laughing' | 'disappointed' | 'celebrating' | 'answering'
export const QMOODS: QMood[] = ['idle', 'talking', 'thinking', 'confused', 'surprised', 'excited', 'laughing', 'disappointed', 'celebrating', 'answering']

export type QMouth = BaseMouth | 'laugh' | 'wavy'
export type QFx = BaseFx | 'q' | 'ha'
export type QMotion = BaseMotion | 'giggle' | 'sway'
export interface QFace extends Omit<BaseFace, 'mouth' | 'fx' | 'motion'> { mouth: QMouth; fx: QFx; motion: QMotion; arm: Arm }

export interface QInfo { id: QCastId; name: string; role: string; level: string; about: string; colour: string; colourName: string }
export const QCAST: Record<QCastId, QInfo> = {
  host: { id: 'host', name: 'Max Spotlight', role: 'Your host', level: 'Host', colour: '#ffd84d', colourName: 'Gold', about: 'The studio host. Loves a dramatic pause, a drum roll and a close finish.' },
  rookie: { id: 'rookie', name: 'Rookie', role: 'Contestant', level: 'Beginner level', colour: '#ff7a59', colourName: 'Coral', about: 'An eager first-timer who trusts gut feelings, answers fast and sometimes rushes. Nervous, but never stops smiling.' },
  professor: { id: 'professor', name: 'Professor', role: 'Contestant', level: 'Expert level', colour: '#3de2ff', colourName: 'Cyan', about: 'A retired university professor who reasons carefully through every option. Knowledgeable, analytical and confident.' },
  joker: { id: 'joker', name: 'Joker', role: 'Contestant', level: 'Wild card', colour: '#ff5cc8', colourName: 'Pink', about: 'A cheerful comedian who loves a pun. Funny, unpredictable and here to entertain.' },
}

const BASE: Record<QMood, QFace> = {
  idle: { lid: 0, arcs: false, pupil: [0, 0], browL: [0, 0], browR: [0, 0], mouth: 'smile', arm: 'rest', fx: 'none', motion: 'bob' },
  talking: { lid: 0, arcs: false, pupil: [0, 0], browL: [-3, -4], browR: [-3, 4], mouth: 'open', arm: 'up', fx: 'none', motion: 'talk' },
  thinking: { lid: 0.15, arcs: false, pupil: [-6, -6], browL: [-5, -10], browR: [3, 8], mouth: 'smirk', arm: 'chin', fx: 'dots', motion: 'tilt' },
  confused: { lid: 0, arcs: false, pupil: [5, -4], browL: [-8, -10], browR: [5, 12], mouth: 'wavy', arm: 'rest', fx: 'q', motion: 'tilt' },
  surprised: { lid: 0, arcs: false, pupil: [0, 0], browL: [-14, -4], browR: [-14, 4], mouth: 'o', arm: 'up', fx: 'bolt', motion: 'jump' },
  excited: { lid: 0, arcs: false, pupil: [0, 0], browL: [-10, -4], browR: [-10, 4], mouth: 'grin', arm: 'up', fx: 'sparkle', motion: 'bounce' },
  laughing: { lid: 0, arcs: true, pupil: [0, 0], browL: [-6, -6], browR: [-6, 6], mouth: 'laugh', arm: 'rest', fx: 'ha', motion: 'giggle' },
  disappointed: { lid: 0.3, arcs: false, pupil: [0, 6], browL: [0, -16], browR: [0, 16], mouth: 'frown', arm: 'rest', fx: 'sweat', motion: 'droop' },
  celebrating: { lid: 0, arcs: true, pupil: [0, 0], browL: [-6, -6], browR: [-6, 6], mouth: 'grin', arm: 'up', fx: 'sparkle', motion: 'hop' },
  answering: { lid: 0.12, arcs: false, pupil: [0, -4], browL: [2, 8], browR: [2, -8], mouth: 'flat', arm: 'point', fx: 'dots', motion: 'lean' },
}

// What makes each one themselves. Only the differences from BASE are listed.
const OWN: Partial<Record<QCastId, Partial<Record<QMood, Partial<QFace>>>>> = {
  host: {
    idle: { mouth: 'grin', browL: [-4, -4], browR: [-4, 4] },
    talking: { arm: 'point', browL: [-6, -6], browR: [-6, 6] },
    excited: { fx: 'sparkle', motion: 'hop' },
    disappointed: { arm: 'chin', mouth: 'o', fx: 'sweat', motion: 'droop' },
  },
  rookie: {
    idle: { fx: 'sweat', pupil: [3, 2], browL: [-4, -8], browR: [-4, 8], mouth: 'smirk' },
    thinking: { arm: 'up', fx: 'sweat' },
    answering: { fx: 'sweat', lid: 0, pupil: [0, 2], mouth: 'o', arm: 'up' },
    celebrating: { mouth: 'o', fx: 'bolt', motion: 'jump', browL: [-12, -4], browR: [-12, 4], arcs: false },
    surprised: { fx: 'bolt', browL: [-16, -4], browR: [-16, 4] },
    disappointed: { fx: 'sweat', mouth: 'wavy', browL: [-2, -14], browR: [-2, 14] },
  },
  professor: {
    idle: { lid: 0.22, mouth: 'flat', browL: [-4, -3], browR: [-4, 3] },
    thinking: { arm: 'chin', mouth: 'flat', lid: 0.3 },
    answering: { arm: 'chin', mouth: 'flat', lid: 0.3, fx: 'none' },
    celebrating: { arcs: false, lid: 0.18, mouth: 'smirk', arm: 'up', fx: 'sparkle', motion: 'bounce', browL: [-4, -6], browR: [-6, 0] },
    disappointed: { arm: 'chin', lid: 0.4, mouth: 'flat', fx: 'none', motion: 'lean' },
    confused: { arm: 'chin', fx: 'q' },
    laughing: { arcs: true, mouth: 'smile', fx: 'none', motion: 'bob' },
  },
  joker: {
    idle: { mouth: 'grin', browL: [-5, -6], browR: [-9, 8] },
    thinking: { arm: 'up', mouth: 'smirk' },
    answering: { mouth: 'grin', arm: 'up', fx: 'none', lid: 0 },
    disappointed: { mouth: 'smirk', fx: 'none', arm: 'up', motion: 'sway', lid: 0.1, browL: [-4, -6], browR: [-4, 6] },
    celebrating: { mouth: 'laugh', motion: 'bounce' },
  },
}

export function qFaceFor(who: QCastId, mood: QMood): QFace {
  return { ...BASE[mood], ...(OWN[who]?.[mood] ?? {}) }
}

export type QView = 'intro' | 'setup' | 'loading' | 'question' | 'locking' | 'result' | 'final'

export interface QState {
  view: QView
  /** whole seconds left, from the quiz service's own clock (null when no round is open) */
  seconds: number | null
  /** the result of the round that just closed, exactly as the service sent it */
  last: RoundResult | null
  /** how many contestants (rookie, professor, joker order) the reveal has reached, 0 to 3; 3 means everyone */
  revealed: number
  /** the service's scoreboard (used for the final) */
  board: Score[]
  /** a character the player is chatting with by clicking */
  speaking: QCastId | null
}

/**
 * Who feels what right now. Every branch reads the service's own data (view, seconds left, picks, scoreboard).
 * Contestants never show an answer or a result before the service has sent it, and they are only "answering" while
 * the service is genuinely asking the panel (after you lock your answer).
 */
export function qMoods(s: QState): Record<QCastId, QMood> {
  const m: Record<QCastId, QMood> = { host: 'idle', rookie: 'idle', professor: 'idle', joker: 'idle' }
  if (s.view === 'intro' || s.view === 'setup') m.host = 'excited'
  else if (s.view === 'loading') m.host = 'thinking'
  else if (s.view === 'question') {
    const t = s.seconds === null ? 'calm' : timeState(s.seconds)
    m.host = t === 'critical' ? 'excited' : t === 'up' ? 'surprised' : 'idle'
  } else if (s.view === 'locking') {
    m.host = 'excited'
    for (const c of CONTESTANT_IDS) m[c] = 'answering'
  } else if (s.view === 'result' && s.last) {
    const r = s.last
    const hold = (i: number) => s.revealed <= i // the reveal has not reached this contestant yet
    CONTESTANT_IDS.forEach((c, i) => {
      if (hold(i)) { m[c] = 'answering'; return }
      const mood = moodOf(r, c)
      if (mood === 'right') m[c] = c === 'rookie' ? 'surprised' : 'celebrating'
      else if (mood === 'wrong') m[c] = c === 'joker' ? 'laughing' : c === 'rookie' ? 'confused' : 'disappointed'
      else m[c] = 'confused'
    })
    if (r.status !== 'scored') m.host = 'surprised'
    else if (s.revealed >= 3) m.host = CONTESTANT_IDS.every((c) => moodOf(r, c) === 'wrong') ? 'disappointed' : 'excited'
    else m.host = 'talking'
  } else if (s.view === 'final') {
    const top = topScorers(s.board)
    m.host = 'excited'
    for (const c of CONTESTANT_IDS) m[c] = top.includes(c) ? 'celebrating' : top.includes('you') ? 'disappointed' : 'idle'
  }
  if (s.speaking && (s.view !== 'locking')) m[s.speaking] = 'talking'
  return m
}
