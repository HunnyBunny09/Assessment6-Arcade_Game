import { test } from 'node:test'
import assert from 'node:assert/strict'
import { usernameOk, usernameRules } from '../app/utils/username.ts'
import { matchRule } from '../app/utils/passwords.ts'
import { GAME_LIST } from '../app/utils/games.ts'

test('usernames follow the gateway rule: 3 to 20 letters, numbers or underscore', () => {
  for (const good of ['abc', 'Belle_99', 'a'.repeat(20), '___']) assert.equal(usernameOk(good), true, good)
  for (const bad of ['ab', 'a'.repeat(21), 'has space', 'dot.name', 'émile', '', 'a-b']) assert.equal(usernameOk(bad), false, bad)
})

test('the live username ticks say which rule is not met', () => {
  assert.deepEqual(usernameRules('').map((r) => r.ok), [false, false])
  assert.deepEqual(usernameRules('ab').map((r) => r.ok), [false, true])
  assert.deepEqual(usernameRules('a b c').map((r) => r.ok), [true, false])
  assert.deepEqual(usernameRules('Belle_99').map((r) => r.ok), [true, true])
})

test('the confirm-password tick needs the same text, not an empty box', () => {
  assert.equal(matchRule('', '').ok, false)
  assert.equal(matchRule('Blue-Kettle-42', '').ok, false)
  assert.equal(matchRule('Blue-Kettle-42', 'Blue-Kettle-42').ok, true)
  assert.equal(matchRule('Blue-Kettle-42', 'blue-kettle-42').ok, false)
})

test('each cabinet has a category badge and a one-line rule', () => {
  assert.deepEqual(GAME_LIST.map((g) => g.badge), ['Mystery / Detective', 'Culinary Chaos', 'Trivia Arena'])
  for (const game of GAME_LIST) {
    assert.ok(game.rule.length > 20 && game.rule.length < 140, game.slug)
    assert.ok(!game.rule.includes('\n'))
  }
})
