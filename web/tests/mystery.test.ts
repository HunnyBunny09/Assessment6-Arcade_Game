import { test } from 'node:test'
import assert from 'node:assert/strict'
import { createNdjsonParser, parseLine } from '../app/utils/ndjson.ts'
import { asGame } from '../app/utils/mystery.ts'

const ID = 'a'.repeat(32)
const GAME = { id: ID, status: 'playing', questions_used: 0, questions_left: 12, history: [], clues: [], searched: [], suspects: [], rooms: [], weapons: [], confirm: null }

test('lines are parsed one event at a time, even when a line is split across chunks', () => {
  const parser = createNdjsonParser()
  assert.deepEqual(parser.push('{"type":"token","text":"Hel'), [])
  assert.deepEqual(parser.push('lo"}\n{"type":"token","text":" there"}\n{"type":"do'), [
    { type: 'token', text: 'Hello' }, { type: 'token', text: ' there' },
  ])
  const done = parser.push(`ne","game":{"id":"x"}}\n`)
  assert.equal(done[0]?.type, 'done')
})

test('a last line without a newline is returned by flush', () => {
  const parser = createNdjsonParser()
  parser.push('{"type":"error","code":"bad_move","message":"No questions left."}')
  assert.deepEqual(parser.flush(), [{ type: 'error', code: 'bad_move', message: 'No questions left.' }])
})

test('junk, wrong shapes and unknown types are ignored', () => {
  for (const bad of ['', 'not json', '42', 'null', '{"type":"token"}', '{"type":"token","text":5}', '{"type":"other"}', '{"type":"done","game":3}']) {
    assert.equal(parseLine(bad), null, bad)
  }
})

test('a game view is only accepted with the fields the screen reads', () => {
  assert.ok(asGame(GAME))
  assert.equal(asGame({ ...GAME, id: 'short' }), null)
  assert.equal(asGame({ ...GAME, status: 'cheating' }), null)
  assert.equal(asGame({ ...GAME, history: 'x' }), null)
  assert.equal(asGame(null), null)
  assert.equal(asGame('x'), null)
})
