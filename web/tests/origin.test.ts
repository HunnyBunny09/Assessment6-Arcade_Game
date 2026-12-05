import { test } from 'node:test'
import assert from 'node:assert/strict'
import { isCrossSite } from '../server/utils/origin.ts'
import { securityHeaders } from '../server/utils/security-headers.ts'

test('same-origin browser calls pass', () => {
  assert.equal(isCrossSite({ secFetchSite: 'same-origin' }), false)
  assert.equal(isCrossSite({ origin: 'http://localhost:3100', host: 'localhost:3100' }), false)
  assert.equal(isCrossSite({ origin: 'https://arcade.local', host: 'internal:3100', forwardedHost: 'arcade.local' }), false)
})

test('another site, or another port on this machine, is refused', () => {
  assert.equal(isCrossSite({ secFetchSite: 'cross-site' }), true)
  assert.equal(isCrossSite({ secFetchSite: 'same-site' }), true)
  assert.equal(isCrossSite({ origin: 'http://localhost:3000', host: 'localhost:3100' }), true)
  assert.equal(isCrossSite({ origin: 'https://evil.example', host: 'localhost:3100' }), true)
  assert.equal(isCrossSite({ origin: 'null', host: 'localhost:3100' }), true)
})

test('a call with no browser headers (curl, tests) passes the origin check', () => {
  assert.equal(isCrossSite({ host: 'localhost:3100' }), false)
})

test('the page policy blocks other sites and framing, in production only', () => {
  const prod = securityHeaders({ dev: false, secure: false })
  const policy = prod['content-security-policy']!
  assert.match(policy, /default-src 'self'/)
  assert.match(policy, /frame-ancestors 'none'/)
  assert.match(policy, /connect-src 'self'/)
  assert.doesNotMatch(policy, /unsafe-eval/)
  assert.equal(prod['x-content-type-options'], 'nosniff')
  assert.equal(securityHeaders({ dev: true, secure: false })['content-security-policy'], undefined)
})

test('HSTS is sent only over HTTPS', () => {
  assert.equal(securityHeaders({ dev: false, secure: false })['strict-transport-security'], undefined)
  assert.match(securityHeaders({ dev: false, secure: true })['strict-transport-security']!, /max-age=31536000/)
})
