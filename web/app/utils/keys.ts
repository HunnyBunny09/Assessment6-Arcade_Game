// Keyboard reading for the 3D arenas. Keys are ignored while the player is typing in a form field.
export interface KeyTarget { tagName?: string; isContentEditable?: boolean }

export function isTypingTarget(target: KeyTarget | null | undefined): boolean {
  if (!target) return false
  const tag = (target.tagName ?? '').toUpperCase()
  return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || target.isContentEditable === true
}

const FORWARD = new Set(['w', 'arrowup'])
const BACK = new Set(['s', 'arrowdown'])
const LEFT = new Set(['a', 'arrowleft'])
const RIGHT = new Set(['d', 'arrowright'])
export const HANDLED_KEYS = new Set([...FORWARD, ...BACK, ...LEFT, ...RIGHT, 'z', 'c', 'e'])

export interface Steer { right: number; forward: number; turn: number }

export function readSteer(down: ReadonlySet<string>): Steer {
  const has = (keys: Set<string>) => [...keys].some((key) => down.has(key))
  return {
    right: (has(RIGHT) ? 1 : 0) - (has(LEFT) ? 1 : 0),
    forward: (has(FORWARD) ? 1 : 0) - (has(BACK) ? 1 : 0),
    turn: (down.has('c') ? 1 : 0) - (down.has('z') ? 1 : 0),
  }
}
