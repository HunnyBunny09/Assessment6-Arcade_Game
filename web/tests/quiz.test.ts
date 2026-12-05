import { test } from 'node:test'
import assert from 'node:assert/strict'
import { cleanTopic, gains, moodOf, parseGame, remaining, standings, timeState, topicProblem, winners, type RoundResult } from '../app/utils/quiz.ts'

const ID = 'b'.repeat(32)
const game = (o: object) => parseGame({ id: ID, topic: 'Space', round: 1, rounds: 5, open: true, finished: false, question: { question: 'Q?', options: ['a', 'b', 'c', 'd'] }, seconds_left: 25, answered: false, scoreboard: [], results: [], ...o })!

test('topics follow the service rule', () => {
  assert.equal(topicProblem('Space'), '')
  assert.equal(topicProblem("Rock & Roll's -best"), '')
  for (const bad of ['', ' ', 'x', 'a'.repeat(41), '<script>', '-start']) assert.notEqual(topicProblem(bad), '', bad)
  assert.equal(cleanTopic('  World   history '), 'World history')
})

test('a reply that is not a game is rejected and a closed round has no question', () => {
  assert.equal(parseGame(null), null)
  assert.equal(parseGame({ id: 'x' }), null)
  assert.equal(game({ open: false }).question, null)
  assert.equal(game({}).question?.options.length, 4)
  assert.equal(game({}).secondsLeft, 25)
})

test('only known players reach the scoreboard, and no answer key is ever read from an open question', () => {
  const g = game({ scoreboard: [{ player: 'you', points: 10 }, { player: 'hacker', points: 99 }], question: { question: 'Q?', options: ['a', 'b', 'c', 'd'], correct: 2 } })
  assert.deepEqual(g.scoreboard, [{ player: 'you', points: 10 }])
  assert.ok(!('correct' in (g.question as object)))
})

test('standings share places on ties and winners are the top scorers', () => {
  const board = [{ player: 'you' as const, points: 20 }, { player: 'rookie' as const, points: 20 }, { player: 'joker' as const, points: 10 }, { player: 'professor' as const, points: 0 }]
  assert.deepEqual(standings(board).map((s) => s.place), [1, 1, 3, 4])
  assert.deepEqual(winners(board), ['you', 'rookie'])
  assert.deepEqual(winners([]), [])
})

test('points gained are the difference between two real boards', () => {
  const before = [{ player: 'you' as const, points: 10 }, { player: 'joker' as const, points: 0 }]
  const now = [{ player: 'you' as const, points: 10 }, { player: 'joker' as const, points: 10 }]
  assert.deepEqual(gains(before, now), { you: 0, joker: 10 })
  assert.deepEqual(gains(null, now), { you: 10, joker: 10 })
})

test('faces come from what the service says each player picked', () => {
  const r = (status: RoundResult['status']): RoundResult => ({ round: 1, question: 'q', options: [], rightOption: 2, picks: { you: 2, rookie: 1, joker: null }, reasons: {}, host: '', status })
  assert.equal(moodOf(r('scored'), 'you'), 'right')
  assert.equal(moodOf(r('scored'), 'rookie'), 'wrong')
  assert.equal(moodOf(r('scored'), 'joker'), 'neutral')
  assert.equal(moodOf(r('scored'), 'professor'), 'neutral')
  assert.equal(moodOf(r('skipped'), 'you'), 'neutral')
  assert.equal(moodOf(null, 'you'), 'neutral')
})

test('the countdown starts from the service number and never goes negative', () => {
  assert.equal(remaining(30, 1000, 1000), 30)
  assert.equal(remaining(30, 1000, 4500), 27)
  assert.equal(remaining(3, 0, 60000), 0)
  assert.deepEqual([20, 10, 5, 1, 0].map(timeState), ['calm', 'low', 'critical', 'critical', 'up'])
})
