import { test } from 'node:test'
import assert from 'node:assert/strict'
import { pickCookies, rewriteSetCookie } from '../server/utils/cookies.ts'

test('the refresh cookie moves from /auth to /api/auth and keeps every safety flag', () => {
  const out = rewriteSetCookie(
    'arcade_refresh=abc123; Max-Age=604800; Path=/auth; expires=Fri, 11 Dec 2026 10:00:00 GMT; HttpOnly; SameSite=strict; Secure',
  )!
  assert.match(out, /Path=\/api\/auth/)
  assert.doesNotMatch(out, /Path=\/auth(;|$)/)
  for (const flag of ['HttpOnly', 'Secure', 'SameSite=strict', 'Max-Age=604800']) assert.ok(out.includes(flag), flag)
})

test('the access cookie keeps Path=/ exactly as the gateway set it', () => {
  const out = rewriteSetCookie('arcade_access=tok.en.value; Max-Age=900; Path=/; HttpOnly; SameSite=lax; Secure')!
  assert.ok(out.includes('Path=/;') || out.endsWith('Path=/'))
  assert.ok(out.includes('SameSite=lax') && out.includes('Secure') && out.includes('HttpOnly'))
})

test('signing out clears the refresh cookie at the rewritten path', () => {
  const out = rewriteSetCookie('arcade_refresh=""; expires=Thu, 01 Jan 1970 00:00:00 GMT; Max-Age=0; Path=/auth; HttpOnly; SameSite=strict; Secure')!
  assert.match(out, /Path=\/api\/auth/)
  assert.match(out, /Max-Age=0/)
})

test('HttpOnly is always present, even if the gateway forgot it', () => {
  assert.match(rewriteSetCookie('arcade_access=x; Path=/')!, /HttpOnly/)
})

test('a Domain attribute is dropped so the cookie stays on this site only', () => {
  assert.doesNotMatch(rewriteSetCookie('arcade_access=x; Domain=evil.example; Path=/; HttpOnly')!, /domain/i)
})

test('a cookie we do not own is never passed to the browser', () => {
  assert.equal(rewriteSetCookie('tracking=1; Path=/'), null)
  assert.equal(rewriteSetCookie(''), null)
})

test('only the two session cookies are forwarded to the gateway', () => {
  const header = 'theme=dark; arcade_access=aaa.bbb.ccc; other=1; arcade_refresh=ref_123-xyz'
  assert.equal(pickCookies(header), 'arcade_access=aaa.bbb.ccc; arcade_refresh=ref_123-xyz')
  assert.equal(pickCookies('theme=dark'), '')
  assert.equal(pickCookies(undefined), '')
})

test('a cookie value with odd characters is refused (no header smuggling)', () => {
  assert.equal(pickCookies('arcade_access=abc\r\nX-Evil: 1'), '')
  assert.equal(pickCookies('arcade_access=abc"; other'), '')
})
