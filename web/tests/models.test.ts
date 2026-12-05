import { test } from 'node:test'
import assert from 'node:assert/strict'
import { MODELS, modelUrl, modelsIn } from '../app/utils/models.ts'
import { FURNITURE, LAYOUT, ROOM_HOTSPOTS, FILES_SPOT, SPAWN, SUSPECT_SPOTS, standPoint } from '../app/utils/mansion.ts'
import { findPath, isFree, type Point } from '../app/utils/walk.ts'

test('every model is a .glb in its own room folder, and ids are unique', () => {
  assert.equal(new Set(MODELS.map((m) => m.id)).size, MODELS.length)
  for (const m of MODELS) { assert.match(m.file, /^[a-z0-9_]+\.glb$/, m.id); assert.equal(modelUrl(m), `/models/${m.room}/${m.file}`) }
  assert.ok(modelsIn('hall').length >= 6)
})

test('a model that blocks walking points at a real collider, and the collider sits where the model stands', () => {
  for (const m of MODELS.filter((x) => x.collider)) {
    const prop = FURNITURE.find((f) => f.name === m.collider)
    assert.ok(prop, `${m.id} needs a "${m.collider}" collider`)
    const [x, , z] = m.at
    assert.ok(x >= prop!.box.x1 - 0.6 && x <= prop!.box.x2 + 0.6 && z >= prop!.box.z1 - 0.6 && z <= prop!.box.z2 + 0.6 || m.id === 'staircase', `${m.id} is far from its collider`)
  }
})

test('the new hall furniture never traps the player or blocks a search spot', () => {
  const goals: Point[] = [...ROOM_HOTSPOTS.map((h) => h.stand), FILES_SPOT.stand]
  SUSPECT_SPOTS.forEach((_, i) => { const p = standPoint('suspect', i); assert.ok(p, `suspect ${i} has a place to stand`); goals.push(p!) })
  for (const g of goals) { assert.ok(isFree(LAYOUT, g.x, g.z), `${g.x},${g.z} is blocked`); assert.ok(findPath(LAYOUT, SPAWN, g), `no route to ${g.x},${g.z}`) }
})

test('hidden colliders only block walking and the staircase stays inside the south alcove', () => {
  const stairs = FURNITURE.find((f) => f.name === 'grand staircase')!
  assert.equal(stairs.hidden, true)
  assert.ok(stairs.box.x1 >= -1.5 && stairs.box.x2 <= 1.5 && stairs.box.z1 >= 1.5 && stairs.box.z2 <= 5)
})
