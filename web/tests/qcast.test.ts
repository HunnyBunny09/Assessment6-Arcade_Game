import { test } from 'node:test'
import assert from 'node:assert/strict'
import { QCAST_IDS, QMOODS, qFaceFor, qMoods, type QState } from '../app/utils/qcast.ts'
import type { RoundResult } from '../app/utils/quiz.ts'

const result = (o: Partial<RoundResult> = {}): RoundResult => ({ round: 1, question: 'q', options: ['a', 'b', 'c', 'd'], rightOption: 2, picks: { you: 2, rookie: 2, professor: 1, joker: null }, reasons: {}, host: 'Well played', status: 'scored', ...o })
const base = (o: Partial<QState> = {}): QState => ({ view: 'question', seconds: 25, last: null, revealed: 3, board: [], speaking: null, ...o })

test('every character has a face for each of the ten moods, and they are really different', () => {
  assert.equal(QMOODS.length, 10)
  for (const who of QCAST_IDS) {
    const faces = QMOODS.map((m) => JSON.stringify(qFaceFor(who, m)))
    assert.equal(new Set(faces).size, 10, `${who} should have 10 distinct faces`)
  }
  assert.notDeepEqual(qFaceFor('rookie', 'idle'), qFaceFor('professor', 'idle'))
})

test('while a question is open nobody pretends to have answered', () => {
  const m = qMoods(base())
  for (const c of ['rookie', 'professor', 'joker'] as const) assert.equal(m[c], 'idle')
  assert.equal(m.host, 'idle')
})

test('the host reacts to the real clock: suspense when it is low, surprise at zero', () => {
  assert.equal(qMoods(base({ seconds: 4 })).host, 'excited')
  assert.equal(qMoods(base({ seconds: 0 })).host, 'surprised')
})

test('contestants are only "answering" while the service is asking the panel', () => {
  const m = qMoods(base({ view: 'locking' }))
  assert.deepEqual(['rookie', 'professor', 'joker'].map((c) => m[c as 'rookie']), ['answering', 'answering', 'answering'])
  assert.notEqual(qMoods(base({ view: 'question' })).rookie, 'answering')
})

test('after a round the faces follow what the service said they picked', () => {
  const m = qMoods(base({ view: 'result', last: result(), revealed: 3 }))
  assert.equal(m.rookie, 'surprised')      // right (a rookie is startled to be right)
  assert.equal(m.professor, 'disappointed') // wrong
  assert.equal(m.joker, 'confused')         // no answer
  const joker = qMoods(base({ view: 'result', last: result({ picks: { you: 1, rookie: 1, professor: 1, joker: 0 } }), revealed: 3 }))
  assert.equal(joker.joker, 'laughing')     // the joker laughs it off
  assert.equal(joker.host, 'disappointed')  // everyone was wrong
})

test('a contestant who has not been revealed yet shows no result', () => {
  const m = qMoods(base({ view: 'result', last: result(), revealed: 1 }))
  assert.equal(m.rookie, 'surprised')
  assert.equal(m.professor, 'answering')
  assert.equal(m.joker, 'answering')
})

test('a skipped or disputed round shows confusion, never a made-up result', () => {
  for (const status of ['skipped', 'disputed'] as const) {
    const m = qMoods(base({ view: 'result', last: result({ status, picks: {}, rightOption: null }), revealed: 3 }))
    assert.deepEqual([m.rookie, m.professor, m.joker], ['confused', 'confused', 'confused'])
    assert.equal(m.host, 'surprised')
  }
})

test('the final celebrates the real top scorers only', () => {
  const m = qMoods(base({ view: 'final', board: [{ player: 'professor', points: 40 }, { player: 'you', points: 10 }, { player: 'rookie', points: 10 }, { player: 'joker', points: 0 }] }))
  assert.equal(m.professor, 'celebrating')
  assert.equal(m.rookie, 'idle')
  const tie = qMoods(base({ view: 'final', board: [{ player: 'joker', points: 20 }, { player: 'rookie', points: 20 }, { player: 'you', points: 0 }, { player: 'professor', points: 0 }] }))
  assert.deepEqual([tie.joker, tie.rookie], ['celebrating', 'celebrating'])
})

test('clicking a character makes them talk, except while the panel is answering', () => {
  assert.equal(qMoods(base({ speaking: 'professor' })).professor, 'talking')
  assert.equal(qMoods(base({ view: 'locking', speaking: 'professor' })).professor, 'answering')
})
