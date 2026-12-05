import { test } from 'node:test'
import assert from 'node:assert/strict'
import { CHAR_W, CHAR_X, ORDER, STATIONS, neighbour, overlappingStations, stationById, type StationId } from '../app/utils/kitchenmap.ts'

test('every station has a unique id and sits inside the stage', () => {
  assert.equal(new Set(STATIONS.map((s) => s.id)).size, STATIONS.length)
  assert.equal(STATIONS.length, 7)
  for (const s of STATIONS) {
    assert.ok(s.box.l >= 0 && s.box.t >= 0, `${s.id} starts inside`)
    assert.ok(s.box.l + s.box.w <= 100.0001 && s.box.t + s.box.h <= 100.0001, `${s.id} ends inside`)
    assert.ok(s.name && s.verb, `${s.id} has words`)
  }
})

test('no two clickable areas cover each other', () => {
  assert.deepEqual(overlappingStations(), [])
})

test('characters have room to stand side by side', () => {
  const xs = Object.values(CHAR_X)
  for (let i = 1; i < xs.length; i++) assert.ok(xs[i]! - xs[i - 1]! >= CHAR_W, `gap ${i}`)
  assert.ok(xs[0]! - CHAR_W / 2 >= 0 && xs[xs.length - 1]! + CHAR_W / 2 <= 100)
})

test('arrow keys walk the stations left to right and stop at the ends', () => {
  assert.equal(ORDER.length, STATIONS.length)
  let id: StationId = ORDER[0]!
  const seen: StationId[] = [id]
  for (let i = 0; i < 12; i++) { id = neighbour(id, 1); seen.push(id) }
  assert.equal(id, ORDER[ORDER.length - 1])
  assert.deepEqual(new Set(seen), new Set(ORDER))
  assert.equal(neighbour(ORDER[0]!, -1), ORDER[0])
  assert.equal(neighbour('chef', -1), ORDER[ORDER.indexOf('chef') - 1])
})

test('the fridge is on the left wall and the judge on the right', () => {
  assert.ok(stationById('fridge').box.l < 5)
  assert.ok(stationById('critic').box.l > 70)
})

import { SPOTS, sceneFor } from '../app/utils/kitchenmap.ts'

test('in every scene the cast fit on the stage without standing on each other', () => {
  for (const [scene, spots] of Object.entries(SPOTS)) {
    const xs = Object.values(spots).sort((a, b) => a - b)
    assert.ok(xs.length >= 2, `${scene} has people`)
    assert.ok(xs[0]! - CHAR_W / 2 >= -0.1 && xs[xs.length - 1]! + CHAR_W / 2 <= 100.1, `${scene} stays on stage`)
    for (let i = 1; i < xs.length; i++) assert.ok(xs[i]! - xs[i - 1]! >= CHAR_W * 0.9, `${scene} gap ${i}`)
  }
})

test('each stage of the game has its own scene', () => {
  assert.equal(sceneFor('intro', 'inspect'), 'studio')
  assert.equal(sceneFor('pantry', 'inspect'), 'fridge')
  assert.equal(sceneFor('cooking', 'inspect'), 'inspect')
  assert.equal(sceneFor('cooking', 'cook'), 'cook')
  assert.equal(sceneFor('cooking', 'judge'), 'judge')
  assert.equal(sceneFor('results', 'cook'), 'judge')
  assert.equal(new Set(['studio', 'fridge', 'inspect', 'cook', 'judge']).size, Object.keys(SPOTS).length)
})

test('the judge is always on the judging set and the inspector on the inspection set', () => {
  assert.ok('critic' in SPOTS.judge); assert.ok('inspector' in SPOTS.inspect); assert.ok('chef' in SPOTS.cook)
})

import { liveLine, pantryLine } from '../app/utils/kitchenscript.ts'
test('the scripted patter reacts to the basket and the attempt, and never states a result', () => {
  assert.match(pantryLine(0), /Fill the basket/)
  assert.match(pantryLine(1), /1 ingredient so far/)
  assert.match(pantryLine(5), /5 ingredients/)
  assert.match(pantryLine(12), /limit/)
  assert.equal(liveLine('inspect', 1, 0).at, 'inspector')
  assert.equal(liveLine('judge', 1, 3).at, 'critic')
  assert.match(liveLine('cook', 2, 3).text, /Attempt 2/)
  assert.match(liveLine('cook', 1, 4).text, /4 ingredients/)
  for (const s of ['inspect', 'cook', 'judge'] as const) assert.doesNotMatch(liveLine(s, 1, 2).text, /\d\s*\/\s*10|passed|served|score/i)
})
