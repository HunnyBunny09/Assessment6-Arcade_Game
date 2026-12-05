import { test } from 'node:test'
import assert from 'node:assert/strict'
import { GatewayDown, callGateway, safeError } from '../server/utils/gateway-client.ts'

interface Seen {
  url: string
  method: string
  headers: Record<string, string>
  body?: string
}

function stub(respond: () => Response) {
  const seen: Seen[] = []
  const fetchImpl = (async (url: URL, init: RequestInit) => {
    seen.push({ url: String(url), method: String(init.method), headers: init.headers as Record<string, string>, body: init.body as string | undefined })
    return respond()
  }) as unknown as typeof fetch
  return { seen, fetchImpl }
}

const BASE = 'http://127.0.0.1:8300'

test('only the two session cookies and the player address are sent to the gateway', async () => {
  const { seen, fetchImpl } = stub(() => Response.json({ username: 'a' }))
  await callGateway({
    baseUrl: BASE, method: 'GET', path: '/me', fetchImpl, clientIp: '203.0.113.7',
    cookieHeader: 'arcade_access=aaa.bbb; theme=dark; arcade_refresh=rrr',
  })
  const sent = seen[0]!
  assert.equal(sent.url, 'http://127.0.0.1:8300/me')
  assert.equal(sent.headers.cookie, 'arcade_access=aaa.bbb; arcade_refresh=rrr')
  assert.equal(sent.headers['x-forwarded-for'], '203.0.113.7')
  assert.deepEqual(Object.keys(sent.headers).sort(), ['accept', 'cookie', 'x-forwarded-for'])
})

test('no internal secret and no browser-supplied header is ever sent', async () => {
  const { seen, fetchImpl } = stub(() => Response.json({}))
  await callGateway({ baseUrl: BASE, method: 'POST', path: '/auth/login', body: '{"a":1}', fetchImpl, clientIp: '1.2.3.4' })
  const names = Object.keys(seen[0]!.headers).join(',').toLowerCase()
  assert.doesNotMatch(names, /secret|authorization|x-player-id|x-request-id/)
})

test('a forged client address is not forwarded', async () => {
  const { seen, fetchImpl } = stub(() => Response.json({}))
  await callGateway({ baseUrl: BASE, method: 'GET', path: '/me', fetchImpl, clientIp: '1.1.1.1, 9.9.9.9\r\nx: y' })
  assert.equal(seen[0]!.headers['x-forwarded-for'], undefined)
})

test('the login answer carries cookies for the browser, with the refresh path rewritten', async () => {
  const headers = new Headers({ 'content-type': 'application/json', 'x-request-id': 'req_0123456789ab' })
  headers.append('set-cookie', 'arcade_access=aaa; Max-Age=900; Path=/; HttpOnly; SameSite=lax; Secure')
  headers.append('set-cookie', 'arcade_refresh=rrr; Max-Age=604800; Path=/auth; HttpOnly; SameSite=strict; Secure')
  headers.append('set-cookie', 'stray=1; Path=/')
  const { fetchImpl } = stub(() => new Response('{"username":"belle","game_id":"GA-1"}', { status: 200, headers }))
  const reply = await callGateway({ baseUrl: BASE, method: 'POST', path: '/auth/login', body: '{}', fetchImpl })
  assert.equal(reply.status, 200)
  assert.deepEqual(reply.json, { username: 'belle', game_id: 'GA-1' })
  assert.equal(reply.setCookies.length, 2)
  assert.match(reply.setCookies[1]!, /Path=\/api\/auth/)
  assert.equal(reply.headers['x-request-id'], 'req_0123456789ab')
})

test('429 keeps Retry-After so the page can say "Try again in N seconds"', async () => {
  const { fetchImpl } = stub(() => new Response(JSON.stringify({ code: 'too_many_requests', message: 'Too many requests. Please wait a moment.' }), {
    status: 429, headers: { 'content-type': 'application/json', 'retry-after': '42' },
  }))
  const reply = await callGateway({ baseUrl: BASE, method: 'POST', path: '/auth/login', body: '{}', fetchImpl })
  assert.equal(reply.status, 429)
  assert.equal(reply.headers['retry-after'], '42')
  assert.deepEqual(reply.json, { code: 'too_many_requests', message: 'Too many requests. Please wait a moment.' })
})

test('an error body is cut down to code and message (no stack trace, no extra fields)', async () => {
  const { fetchImpl } = stub(() => new Response(
    JSON.stringify({ code: 'game_error', message: 'The game had a problem.', trace: 'Traceback (most recent call last)', secret: 'x' }),
    { status: 502, headers: { 'content-type': 'application/json' } },
  ))
  const reply = await callGateway({ baseUrl: BASE, method: 'GET', path: '/x', fetchImpl })
  assert.deepEqual(reply.json, { code: 'game_error', message: 'The game had a problem.' })
})

test('a page of HTML or a traceback becomes a clean error', async () => {
  for (const text of ['<html>Traceback (most recent call last): secret internals</html>', 'Internal Server Error']) {
    const { fetchImpl } = stub(() => new Response(text, { status: 500, headers: { 'content-type': 'text/html' } }))
    const reply = await callGateway({ baseUrl: BASE, method: 'GET', path: '/x', fetchImpl })
    assert.equal(reply.status, 500)
    assert.doesNotMatch(JSON.stringify(reply.json), /Traceback|internals|html/i)
    assert.deepEqual(reply.json, { code: 'game_error', message: 'The game had a problem. Please try again.' })
  }
})

test('a success that is not JSON is turned into a 502, never passed on', async () => {
  const { fetchImpl } = stub(() => new Response('<html>hi</html>', { status: 200 }))
  const reply = await callGateway({ baseUrl: BASE, method: 'GET', path: '/x', fetchImpl })
  assert.equal(reply.status, 502)
})

test('a streamed reply is passed through line by line', async () => {
  const lines = '{"type":"token","text":"I "}\n{"type":"token","text":"was out."}\n{"type":"done"}\n'
  const { fetchImpl } = stub(() => new Response(lines, { status: 200, headers: { 'content-type': 'application/x-ndjson' } }))
  const reply = await callGateway({ baseUrl: BASE, method: 'POST', path: '/games/mystery/games/x/ask', body: '{}', stream: true, fetchImpl })
  assert.ok(reply.stream)
  assert.equal(await new Response(reply.stream).text(), lines)
})

test('a stream request that fails is a normal JSON error, not a broken stream', async () => {
  const { fetchImpl } = stub(() => new Response(JSON.stringify({ code: 'not_allowed_now', message: 'Answer first.' }), {
    status: 409, headers: { 'content-type': 'application/json' },
  }))
  const reply = await callGateway({ baseUrl: BASE, method: 'POST', path: '/x', body: '{}', stream: true, fetchImpl })
  assert.equal(reply.stream, undefined)
  assert.equal(reply.status, 409)
  assert.deepEqual(reply.json, { code: 'not_allowed_now', message: 'Answer first.' })
})

test('a gateway that is down becomes GatewayDown', async () => {
  const fetchImpl = (async () => { throw new TypeError('fetch failed') }) as unknown as typeof fetch
  await assert.rejects(callGateway({ baseUrl: BASE, method: 'GET', path: '/me', fetchImpl }), GatewayDown)
})

test('safeError never lets odd codes or long messages through', () => {
  assert.deepEqual(safeError(500, { code: '<script>', message: 'x' }), { code: 'game_error', message: 'The game had a problem. Please try again.' })
  assert.deepEqual(safeError(404, { code: 'not_found', message: 'y'.repeat(500) }), { code: 'not_found', message: 'Not found.' })
  assert.deepEqual(safeError(401, null), { code: 'sign_in_failed', message: 'Please sign in again.' })
})
