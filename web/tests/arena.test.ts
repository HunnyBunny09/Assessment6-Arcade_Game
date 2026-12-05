import { test } from 'node:test'
import assert from 'node:assert/strict'
import { findPath, isFree, slide, PLAYER_RADIUS, type Point } from '../app/utils/walk.ts'
import { isTypingTarget, readSteer } from '../app/utils/keys.ts'
import { toScreen } from '../app/utils/screen.ts'
import { FILES_SPOT, LAYOUT, roomCenter, roomIndexAt, ROOM_HOTSPOTS, SPAWN, SUSPECT_SPOTS, nearestTarget, standPoint } from '../app/utils/mansion.ts'

/** Walk a route the way the game does (small steps, sliding along walls) and report where it ends up. */
function walkRoute(route: Point[], start: Point): Point {
  let at = start
  for (const goal of route) {
    for (let step = 0; step < 400; step++) {
      const dx = goal.x - at.x
      const dz = goal.z - at.z
      const dist = Math.hypot(dx, dz)
      if (dist < 0.12) break
      const move = Math.min(dist, 0.1)
      at = slide(LAYOUT, at, (dx / dist) * move, (dz / dist) * move)
    }
  }
  return at
}

test('the detective cannot walk through a wall', () => {
  // from the hallway straight north into the Study's wall at z = -1.5 (x = -6 is not a doorway)
  let at: Point = { x: -6, z: -0.6 }
  for (let i = 0; i < 60; i++) at = slide(LAYOUT, at, 0, -0.1)
  assert.ok(at.z > -1.5 + PLAYER_RADIUS - 0.05, `ended at z=${at.z}`)
})

test('the detective slides along a wall instead of sticking', () => {
  const from: Point = { x: -6, z: -0.7 }
  const next = slide(LAYOUT, from, 0.1, -0.5)
  assert.ok(next.x > from.x)
})

test('the doorway at x = -4 lets the detective into the Study', () => {
  let at: Point = { x: -4, z: -0.6 }
  for (let i = 0; i < 80; i++) at = slide(LAYOUT, at, 0, -0.1)
  assert.ok(at.z < -2.5, `ended at z=${at.z}`)
})

test('every standing spot, suspect and search point is on open floor', () => {
  assert.ok(isFree(LAYOUT, SPAWN.x, SPAWN.z))
  for (const h of ROOM_HOTSPOTS) assert.ok(isFree(LAYOUT, h.stand.x, h.stand.z), JSON.stringify(h.stand))
  assert.ok(isFree(LAYOUT, FILES_SPOT.stand.x, FILES_SPOT.stand.z))
  SUSPECT_SPOTS.forEach((_, i) => assert.ok(standPoint('suspect', i), `suspect ${i}`))
})

test('click-to-walk routes reach every room, suspect and the case files', () => {
  const goals: Point[] = [...ROOM_HOTSPOTS.map((h) => h.stand), FILES_SPOT.stand,
    ...SUSPECT_SPOTS.map((_, i) => standPoint('suspect', i)!)]
  for (const goal of goals) {
    const route = findPath(LAYOUT, SPAWN, goal)
    assert.ok(route && route.length > 0, `no route to ${JSON.stringify(goal)}`)
    const end = walkRoute(route!, SPAWN)
    assert.ok(Math.hypot(end.x - goal.x, end.z - goal.z) < 0.3, `stopped at ${JSON.stringify(end)} for ${JSON.stringify(goal)}`)
  }
})

test('a click inside furniture or a wall goes to the nearest open spot', () => {
  const route = findPath(LAYOUT, SPAWN, { x: -4.2, z: -4.5 }) // on the desk
  assert.ok(route)
  const end = route![route!.length - 1]!
  assert.ok(isFree(LAYOUT, end.x, end.z))
})

test('standing at a hotspot, the right target is nearest and walls do not count', () => {
  const study = nearestTarget(ROOM_HOTSPOTS[0]!.stand)
  assert.deepEqual([study?.kind, study?.index], ['room', 0])
  const desk = nearestTarget(FILES_SPOT.stand)
  assert.deepEqual([desk?.kind, desk?.index], ['files', 0])
  const margaret = nearestTarget({ x: -6.1, z: 0.0 })
  assert.deepEqual([margaret?.kind, margaret?.index], ['suspect', 0])
  assert.equal(nearestTarget(SPAWN), null)
  // Agnes is in the Kitchen, just behind the wall: no talking through it
  const hall = nearestTarget({ x: 6.2, z: 1.2 })
  assert.notDeepEqual([hall?.kind, hall?.index], ['suspect', 2])
})

test('keys steer, and typing in a form field is left alone', () => {
  assert.deepEqual(readSteer(new Set(['w', 'd'])), { right: 1, forward: 1, turn: 0 })
  assert.deepEqual(readSteer(new Set(['arrowleft', 'arrowdown', 'z'])), { right: -1, forward: -1, turn: -1 })
  assert.deepEqual(readSteer(new Set(['a', 'd'])), { right: 0, forward: 0, turn: 0 })
  assert.equal(isTypingTarget({ tagName: 'input' }), true)
  assert.equal(isTypingTarget({ tagName: 'SELECT' }), true)
  assert.equal(isTypingTarget({ tagName: 'DIV', isContentEditable: true }), true)
  assert.equal(isTypingTarget({ tagName: 'CANVAS' }), false)
  assert.equal(isTypingTarget(null), false)
})

test('screen positions: the look-at point is in the middle, things to the right are right, behind is hidden', () => {
  const view = { pos: [0, 0, 10] as [number, number, number], look: [0, 0, 0] as [number, number, number], fov: 90, width: 800, height: 400 }
  const mid = toScreen(view, 0, 0, 0)
  assert.ok(mid.visible && Math.abs(mid.x - 400) < 1 && Math.abs(mid.y - 200) < 1)
  assert.ok(toScreen(view, 3, 0, 0).x > 400)
  assert.ok(toScreen(view, 0, 3, 0).y < 200)
  assert.equal(toScreen(view, 0, 0, 20).visible, false)
})

test('the camera leans towards the middle of a room, and not in the hallway', () => {
  assert.deepEqual(roomCenter({ x: -4.2, z: -3.5 }), { x: -4.25, z: -3.25 })
  assert.equal(roomCenter({ x: 0, z: 0 }), null)
  assert.equal(roomCenter({ x: -4, z: -1.5 }), null)
})

test('the current room is known from where the detective stands', () => {
  assert.equal(roomIndexAt({ x: -4.2, z: -3.5 }), 0)
  assert.equal(roomIndexAt({ x: 4.6, z: -3.6 }), 1)
  assert.equal(roomIndexAt({ x: -6, z: 3.2 }), 2)
  assert.equal(roomIndexAt({ x: 5.3, z: 3.6 }), 3)
  assert.equal(roomIndexAt({ x: 0, z: 0 }), -1)
})
