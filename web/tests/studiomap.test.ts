import { test } from 'node:test'
import assert from 'node:assert/strict'
import { CHAR_FOOT, CHAR_H, CHAR_X, PADS, PAD_COUNT, SPOTS, THEMES, TOKEN_HOME, TOKEN_SIZE, charW, neighbour, overlaps, padAt, padForKey, themeFor, tokenSpot } from '../app/utils/studiomap.ts'

test('no clickable area covers another one', () => assert.deepEqual(overlaps(), []))

test('everything stays inside the stage', () => {
  for (const b of [...SPOTS.map((s) => s.box), ...PADS, TOKEN_HOME]) { assert.ok(b.l >= 0 && b.t >= 0 && b.l + b.w <= 100.01 && b.t + b.h <= 100.01, JSON.stringify(b)) }
  for (const id of ['host', 'rookie', 'professor', 'joker'] as const) { assert.ok(CHAR_X[id] - charW(id) / 2 >= 0 && CHAR_X[id] + charW(id) / 2 <= 100, id); assert.ok(CHAR_FOOT + CHAR_H[id] <= 100) }
})

test('there are exactly four podiums, in the order of the service options 0 to 3', () => {
  assert.equal(PADS.length, PAD_COUNT)
  assert.ok(PADS.every((p, i) => i === 0 || p.l > PADS[i - 1]!.l))
  PADS.forEach((p, n) => assert.equal(padAt(p.l + p.w / 2, p.t + p.h / 2), n))
  assert.equal(padAt(2, 2), null)
})

test('the token rests on the podium you chose, or at home', () => {
  const home = tokenSpot(null)
  assert.ok(home.l >= TOKEN_HOME.l && home.l + TOKEN_SIZE.w <= TOKEN_HOME.l + TOKEN_HOME.w)
  PADS.forEach((p, n) => { const t = tokenSpot(n); assert.ok(t.l >= p.l && t.l + TOKEN_SIZE.w <= p.l + p.w) })
  assert.deepEqual(tokenSpot(9), home)
})

test('keys pick podiums: a to d, 1 to 4, and the arrows', () => {
  assert.deepEqual(['a', 'B', 'c', 'D'].map((k) => padForKey(k, null)), [0, 1, 2, 3])
  assert.deepEqual(['1', '2', '3', '4'].map((k) => padForKey(k, null)), [0, 1, 2, 3])
  assert.equal(padForKey('ArrowRight', null), 0)
  assert.equal(padForKey('ArrowRight', 3), 3)
  assert.equal(padForKey('ArrowLeft', 2), 1)
  assert.equal(padForKey('ArrowLeft', null), 3)
  assert.equal(padForKey('x', null), undefined)
  assert.equal(padForKey('5', null), undefined)
})

test('arrow keys walk the studio from left to right and stop at the ends', () => {
  assert.equal(neighbour('host', -1), 'host')
  assert.equal(neighbour('host', 1), 'board')
  assert.equal(neighbour('joker', 1), 'joker')
})

test('five rounds, five different looks, and the last one is always the Final Showdown', () => {
  assert.equal(THEMES.length, 5)
  assert.equal(new Set(THEMES.map((t) => t.name)).size, 5)
  assert.deepEqual([1, 2, 3, 4, 5].map((r) => themeFor(r, 5).id), ['mystery', 'logic', 'observation', 'pressure', 'showdown'])
  assert.equal(themeFor(3, 3).id, 'showdown')
  assert.equal(themeFor(0, 5).id, 'mystery')
})
