import { test } from 'node:test'
import assert from 'node:assert/strict'
import { ASK_CHIPS, CASE_TOPICS, COMPARE_CHIPS, buildHints, lastFilesMissed, usedTopics } from '../app/utils/notebook.ts'
import { askedSuspectIds, badgeColor, lineKind, speakerLabel, type MysteryGame } from '../app/utils/mystery.ts'

const base: MysteryGame = {
  id: 'a'.repeat(32), title: 'T', intro: 'I', status: 'playing', questions_used: 0, questions_left: 12, max_question_length: 200,
  history: [], clues: [], searched: [],
  suspects: [{ id: 's1', name: 'Lady Margaret Blackthorn', role: 'The wife' }, { id: 's2', name: 'Victor Hale', role: 'A partner' }],
  rooms: [{ id: 'r1', name: 'The Study' }, { id: 'r2', name: 'The Library' }],
  weapons: [], confirm: null,
}

test('chips fit the limits the game enforces', () => {
  for (const text of [...ASK_CHIPS, ...COMPARE_CHIPS, ...CASE_TOPICS.map((t) => t.query)]) assert.ok(text.length <= 200, text)
  assert.equal(new Set(CASE_TOPICS.map((t) => t.query)).size, CASE_TOPICS.length)
})

test('the first hints are the rooms and suspects not tried yet, and never a verdict', () => {
  const hints = buildHints(base)
  assert.deepEqual(hints.slice(0, 4).map((h) => h.id), ['room-r1', 'room-r2', 'who-s1', 'who-s2'])
  assert.ok(hints.every((h) => !/killer|murderer|guilty|did it/i.test(h.text)))
})

test('hints move on once a room is searched or a suspect has answered', () => {
  const game = { ...base, searched: ['r1'], history: [{ who: 'you', text: 'Hi' }, { who: 'Victor Hale', text: 'Hello.' }] }
  const ids = buildHints(game).map((h) => h.id)
  assert.ok(!ids.includes('room-r1') && ids.includes('room-r2'))
  assert.ok(!ids.includes('who-s2') && ids.includes('who-s1'))
  assert.deepEqual([...askedSuspectIds(game)], ['s2'])
})

test('a topic already looked up is not suggested again', () => {
  const first = CASE_TOPICS[0]!
  const game = { ...base, searched: ['r1', 'r2'], history: [{ who: 'you', text: first.query }, { who: 'files', text: 'x' }] }
  assert.ok(usedTopics(game).has(first.query))
  assert.ok(!buildHints(game).some((h) => h.id === `topic-${first.query}`))
})

test('when everything is explored the hint points at comparing and accusing; when the case is over there are none', () => {
  const names = base.suspects.map((s) => ({ who: s.name, text: '.' }))
  const topics = CASE_TOPICS.map((t) => ({ who: 'you', text: t.query }))
  const done = { ...base, searched: ['r1', 'r2'], history: [...names, ...topics] }
  assert.deepEqual(buildHints(done).map((h) => h.id), ['compare', 'accuse'])
  assert.deepEqual(buildHints({ ...done, status: 'won' }), [])
})

test('a files search that found nothing is noticed', () => {
  assert.equal(lastFilesMissed({ history: [{ who: 'you', text: 'who did it' }, { who: 'files', text: 'The case files say nothing about that.' }] }), true)
  assert.equal(lastFilesMissed({ history: [{ who: 'files', text: 'Answer (Sources: a.md)' }] }), false)
  assert.equal(lastFilesMissed({ history: [] }), false)
})

test('log lines are told apart by kind, label and colour', () => {
  assert.equal(lineKind('you'), 'you')
  assert.equal(lineKind('clue'), 'clue')
  assert.equal(lineKind('Victor Hale'), 'suspect')
  assert.equal(speakerLabel('files'), 'Case files')
  assert.notEqual(badgeColor(base, 'Victor Hale'), badgeColor(base, 'Lady Margaret Blackthorn'))
  assert.notEqual(badgeColor(base, 'clue'), badgeColor(base, 'files'))
})
