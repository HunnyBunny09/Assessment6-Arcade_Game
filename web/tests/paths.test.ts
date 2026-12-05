import { test } from 'node:test'
import assert from 'node:assert/strict'
import { AUTH_ACTIONS, MAX_BODY_BYTES, checkBody, decideGameRequest } from '../server/utils/paths.ts'

const ID = 'a'.repeat(32)

const ALLOWED: Array<[string, string, string, boolean]> = [
  ['mystery', 'POST', 'games', false],
  ['mystery', 'GET', `games/${ID}`, false],
  ['mystery', 'POST', `games/${ID}/ask`, true],
  ['mystery', 'POST', `games/${ID}/compare`, true],
  ['mystery', 'POST', `games/${ID}/search`, false],
  ['mystery', 'POST', `games/${ID}/files`, false],
  ['mystery', 'POST', `games/${ID}/accuse`, false],
  ['mystery', 'POST', `games/${ID}/confirm`, false],
  ['kitchen', 'POST', 'orders', false],
  ['kitchen', 'GET', `orders/${ID}`, false],
  ['quiz', 'POST', 'games', false],
  ['quiz', 'GET', `games/${ID}`, false],
  ['quiz', 'POST', `games/${ID}/answer`, false],
  ['quiz', 'POST', `games/${ID}/next`, false],
]

for (const [game, method, path, stream] of ALLOWED) {
  test(`${method} ${game}/${path.replace(ID, '<id>')} is allowed`, () => {
    const decision = decideGameRequest(method, game, path)
    assert.ok(decision.ok)
    if (decision.ok) {
      assert.equal(decision.gatewayPath, `/games/${game}/${path}`)
      assert.equal(decision.stream, stream)
    }
  })
}

test('only the two Mystery question routes stream', () => {
  const streamed = ALLOWED.filter((row) => row[3]).map((row) => row[2].split('/').pop())
  assert.deepEqual(streamed, ['ask', 'compare'])
})

test('the wrong method gets 405 with the Allow header', () => {
  const get = decideGameRequest('GET', 'mystery', 'games')
  assert.ok(!get.ok && get.status === 405 && get.allow === 'POST')
  const post = decideGameRequest('POST', 'kitchen', `orders/${ID}`)
  assert.ok(!post.ok && post.status === 405 && post.allow === 'GET')
})

const NOT_FOUND = [
  ['mystery', 'games/score'],
  ['quiz', `games/${ID}/score`],
  ['quiz', 'results'],
  ['kitchen', `orders/${ID}/score`],
  ['mystery', `games/${ID.toUpperCase()}`],
  ['mystery', `games/${'a'.repeat(31)}`],
  ['mystery', `games/${ID}/`],
  ['mystery', `games//${'ask'}`],
  ['mystery', `games/${ID}/../${ID}`],
  ['mystery', '../auth/login'],
  ['mystery', `games/${ID}/ask?x=1`],
  ['mystery', ''],
  ['nowhere', 'games'],
  ['__proto__', 'games'],
  ['constructor', 'games'],
] as const

for (const [game, path] of NOT_FOUND) {
  test(`${game}/${path} is not on the list`, () => {
    const decision = decideGameRequest('POST', game, path)
    assert.ok(!decision.ok && decision.status === 404)
  })
}

test('there is no way to send a score: every game path is a play action', () => {
  for (const game of ['mystery', 'kitchen', 'quiz']) {
    for (const path of ['score', 'scores', 'result', 'results', 'leaderboard', `games/${ID}/points`]) {
      assert.ok(!decideGameRequest('POST', game, path).ok, `${game}/${path}`)
    }
  }
})

test('auth actions are an exact list', () => {
  assert.deepEqual(Object.keys(AUTH_ACTIONS).sort(), ['forgot', 'login', 'logout', 'logout-all', 'refresh', 'register', 'reset'])
  assert.equal(AUTH_ACTIONS.login!.path, '/auth/login')
  assert.equal(Object.hasOwn(AUTH_ACTIONS, 'toString'), false)
})

test('a body must be a small JSON object', () => {
  assert.deepEqual(checkBody('{"a":1}', true), { ok: true, body: '{"a":1}' })
  assert.deepEqual(checkBody('', false), { ok: true, body: undefined })
  for (const bad of ['', '{not json', '[1,2]', '"text"', 'null']) {
    const result = checkBody(bad, true)
    assert.ok(!result.ok && result.status === 422, bad)
  }
  const big = checkBody(JSON.stringify({ q: 'x'.repeat(MAX_BODY_BYTES) }), true)
  assert.ok(!big.ok && big.status === 413)
})
