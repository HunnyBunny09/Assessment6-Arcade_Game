import { test } from 'node:test'
import assert from 'node:assert/strict'
import { parseBoard, youOutsideTop, medal, BOARD_COLUMNS } from '../app/utils/leaderboard.ts'

const reply = {
  game: 'quiz', rule: 'Most points.',
  top: [{ rank: 1, username: 'ana', game_id: 'a1', total_points: 90, games_finished: 3 }],
  you: { rank: 14, username: 'bo', game_id: 'b2', total_points: 5, games_finished: 1 },
}

test('rows use each game\'s own field names', () => {
  const b = parseBoard('quiz', reply)
  assert.deepEqual(b.top[0], { rank: 1, username: 'ana', game_id: 'a1', first: 90, second: 3 })
  assert.equal(parseBoard('mystery', { top: [{ username: 'x', game_id: 'g', cases_solved: 2, questions_used: 20 }] }).top[0]!.first, 2)
  assert.equal(BOARD_COLUMNS.kitchen.labels[1], 'Redos')
})

test('a player outside the top 10 is still shown', () => {
  assert.equal(youOutsideTop(parseBoard('quiz', reply)), true)
  assert.equal(youOutsideTop(parseBoard('quiz', { ...reply, you: reply.top[0] })), false)
  assert.equal(youOutsideTop(parseBoard('quiz', { ...reply, you: null })), false)
})

test('odd replies never crash or leak extra fields', () => {
  for (const bad of [null, 'x', 5, {}, { top: 'no' }, { top: [null, 3, {}] }]) {
    const b = parseBoard('quiz', bad)
    assert.deepEqual(b.top, [])
    assert.equal(b.you, null)
  }
  const withEmail = parseBoard('quiz', { top: [{ username: 'a', game_id: 'g', email: 'a@b.c' }] })
  assert.ok(!('email' in withEmail.top[0]!))
  assert.equal(parseBoard('quiz', { top: Array.from({ length: 30 }, (_, i) => ({ username: `p${i}` })) }).top.length, 10)
})

test('medals for the first three only', () => {
  assert.deepEqual([1, 2, 3, 4].map(medal), ['🥇', '🥈', '🥉', ''])
})
