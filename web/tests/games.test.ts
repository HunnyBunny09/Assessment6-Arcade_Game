import { test } from 'node:test'
import assert from 'node:assert/strict'
import { GAME_LIST, gameInfo } from '../app/utils/games.ts'

test('there are exactly three games, each with its own framework and theme', () => {
  assert.deepEqual(GAME_LIST.map((g) => g.slug), ['mystery', 'kitchen', 'quiz'])
  assert.equal(new Set(GAME_LIST.map((g) => g.theme)).size, 3)
  assert.equal(new Set(GAME_LIST.map((g) => g.framework)).size, 3)
})

test('gameInfo only knows the three games', () => {
  assert.equal(gameInfo('quiz')?.title, 'Quiz Showdown')
  for (const bad of ['', 'admin', '../x', undefined, 7]) assert.equal(gameInfo(bad), undefined)
})
