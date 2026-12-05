import { test } from 'node:test'
import assert from 'node:assert/strict'
import { NETWORK_PROBLEM, describeProblem, problemFrom, retryText } from '../app/utils/problems.ts'
import { meetsRules, passwordRules } from '../app/utils/passwords.ts'
import { safeNext } from '../app/utils/nextpath.ts'
import { cleanResetToken, readResetToken } from '../app/utils/reset-token.ts'

const REAL_TOKEN = 'kN3x9Qe_7TzW1mV8bYcR2dFhJ5uLpA0sXgOiE4wHnZk'

test('Retry-After becomes "Try again in N seconds"', () => {
  assert.equal(retryText(42), 'Try again in 42 seconds.')
  assert.equal(retryText(1), 'Try again in 1 second.')
  assert.equal(retryText(0), 'Try again in 1 second.')
  assert.equal(retryText(300), 'Try again in 5 minutes.')
  assert.equal(retryText(3600), 'Try again in 60 minutes.')
  assert.equal(retryText(7200), 'Try again in 2 hours.')
})

test('a 429 from the gateway shows the wait taken from the header', () => {
  const problem = problemFrom(429, { code: 'too_many_requests', message: 'Too many requests. Please wait a moment.' }, '42')
  assert.equal(problem.retryAfter, 42)
  assert.equal(describeProblem(problem), 'Too many requests. Please wait a moment. Try again in 42 seconds.')
})

test('errors keep the server message, and only the server message', () => {
  assert.equal(problemFrom(401, { code: 'sign_in_failed', message: 'Email or password is wrong.' }).message, 'Email or password is wrong.')
  assert.equal(problemFrom(500, '<html>Traceback</html>').message, 'Something went wrong. Please try again.')
  assert.equal(problemFrom(422, { message: 'x'.repeat(400) }).message, 'That did not work. Please try again.')
  assert.equal(problemFrom(500, null).code, 'error')
})

test('a server error shows its reference so a log line can be found', () => {
  const text = describeProblem(problemFrom(502, { code: 'game_error', message: 'The game had a problem. Please try again.' }, null, 'req_0123456789ab'))
  assert.match(text, /\(Reference req_0123456789ab\)$/)
  assert.doesNotMatch(describeProblem(problemFrom(409, { code: 'taken', message: 'Taken.' }, null, 'req_0123456789ab')), /Reference/)
  assert.equal(problemFrom(500, {}, null, 'req_zzz; DROP').requestId, undefined)
})

test('a lost connection has its own message', () => {
  assert.equal(describeProblem(NETWORK_PROBLEM), "Can't reach the arcade. Check your connection and try again.")
})

test('the live password ticks follow the gateway rules', () => {
  const ticks = (...args: [string, string?, string?]) => passwordRules(...args).map((rule) => rule.ok)
  assert.deepEqual(ticks(''), [false, false])
  assert.deepEqual(ticks('short'), [false, true])
  assert.deepEqual(ticks('Blue-Kettle-Sunrise-42'), [true, true])
  assert.deepEqual(ticks('belle@gmail.com', 'Belle@Gmail.com', 'belle'), [true, false])
  assert.deepEqual(ticks('bellestrelle', 'x@y.com', 'BelleStrelle'), [true, false])
  assert.deepEqual(ticks('x'.repeat(257)), [false, true])
  assert.equal(meetsRules(passwordRules('Blue-Kettle-Sunrise-42', 'a@b.com', 'belle')), true)
  assert.equal(meetsRules(passwordRules('short', 'a@b.com', 'belle')), false)
})

test('after sign-in the player only goes to a path on this site', () => {
  assert.equal(safeNext('/games/quiz'), '/games/quiz')
  assert.equal(safeNext('/games/mystery/leaderboard?x=1'), '/games/mystery/leaderboard?x=1')
  assert.equal(safeNext(['/games/kitchen', '/other']), '/games/kitchen')
  for (const bad of ['//evil.example', 'https://evil.example', '/\\evil.example', 'javascript:alert(1)', '/a@evil.example',
    '/login', '/login?next=/', '/reset-password', '', undefined, null, 42, '/' + 'a'.repeat(300), '/x#token=abc', 'games']) {
    assert.equal(safeNext(bad), '/', String(bad).slice(0, 30))
  }
  assert.equal(safeNext('//evil.example', '/games'), '/games')
})

test('the reset token is read from the fragment, not the query', () => {
  assert.equal(readResetToken(`#token=${REAL_TOKEN}`), REAL_TOKEN)
  assert.equal(readResetToken(`token=${REAL_TOKEN}`), REAL_TOKEN)
  assert.equal(readResetToken(`?token=${REAL_TOKEN}`), null)
  for (const bad of ['', '#', '#token=', '#token=short', `#token=${REAL_TOKEN}%0d%0a`, '#token=<script>alert(1)</script>aaaaaaaaaaaa', '#other=1']) {
    assert.equal(readResetToken(bad), null, bad)
  }
})

test('a pasted reset code is trimmed and checked', () => {
  assert.equal(cleanResetToken(`  ${REAL_TOKEN}\n`), REAL_TOKEN)
  assert.equal(cleanResetToken('not a token!'), null)
  assert.equal(cleanResetToken(undefined), null)
})
