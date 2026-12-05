// The only code that talks to the FastAPI gateway. It sends nothing but the two session cookies and the player's
// address. It never sends a secret: the internal secret lives between the gateway and the games, not here.
import { pickCookies, rewriteSetCookie } from './cookies.ts'

export class GatewayDown extends Error {}

const PASSED_HEADERS = ['retry-after', 'allow', 'x-request-id'] as const
const IP_SHAPE = /^[0-9a-fA-F:.]{2,45}$/

export interface GatewayCall {
  baseUrl: string
  method: 'GET' | 'POST'
  path: string
  body?: string
  cookieHeader?: string | null
  clientIp?: string | null
  stream?: boolean
  fetchImpl?: typeof fetch
  timeoutMs?: number
}

export interface GatewayReply {
  status: number
  json?: unknown
  stream?: ReadableStream<Uint8Array>
  headers: Record<string, string>
  setCookies: string[]
}

export interface ApiError {
  code: string
  message: string
}

export function genericError(status: number): ApiError {
  if (status === 401) return { code: 'sign_in_failed', message: 'Please sign in again.' }
  if (status === 404) return { code: 'not_found', message: 'Not found.' }
  if (status === 405) return { code: 'method_not_allowed', message: 'That action is not allowed here.' }
  if (status === 429) return { code: 'too_many_requests', message: 'Too many requests. Please wait a moment.' }
  if (status >= 500) return { code: 'game_error', message: 'The game had a problem. Please try again.' }
  return { code: 'invalid_input', message: 'That request could not be processed.' }
}

/** Keep only {code, message} from an error body, so a stack trace or an extra field can never reach the page. */
export function safeError(status: number, body: unknown): ApiError {
  const source = typeof body === 'object' && body !== null ? (body as Record<string, unknown>) : {}
  const code = typeof source.code === 'string' && /^[a-z_]{1,40}$/.test(source.code) ? source.code : null
  const message = typeof source.message === 'string' && source.message.length <= 300 ? source.message : null
  return code && message ? { code, message } : genericError(status)
}

export async function callGateway(call: GatewayCall): Promise<GatewayReply> {
  const send = call.fetchImpl ?? fetch
  const headers: Record<string, string> = {
    accept: call.stream ? 'application/x-ndjson, application/json' : 'application/json',
  }
  if (call.body !== undefined) headers['content-type'] = 'application/json'
  const cookie = pickCookies(call.cookieHeader)
  if (cookie) headers.cookie = cookie
  if (call.clientIp && IP_SHAPE.test(call.clientIp)) headers['x-forwarded-for'] = call.clientIp

  let response: Response
  try {
    response = await send(new URL(call.path, call.baseUrl), {
      method: call.method,
      headers,
      body: call.body,
      redirect: 'manual',
      signal: AbortSignal.timeout(call.timeoutMs ?? 90_000),
    })
  } catch (error) {
    // Say why in the terminal that runs Nuxt (never in the reply to the browser).
    const why = error instanceof Error ? `${error.name}: ${error.message}` : 'unknown'
    const cause = (error as { cause?: { code?: string } })?.cause?.code ?? ''
    console.error(`[gateway] ${call.method} ${call.path} failed: ${why} ${cause}`.trim())
    throw new GatewayDown('The game server is not answering.')
  }

  const passed: Record<string, string> = {}
  for (const name of PASSED_HEADERS) {
    const value = response.headers.get(name)
    if (value) passed[name] = value
  }
  const setCookies = response.headers
    .getSetCookie()
    .map(rewriteSetCookie)
    .filter((line): line is string => line !== null)

  const contentType = response.headers.get('content-type') ?? ''
  if (call.stream && response.ok && response.body && contentType.includes('application/x-ndjson')) {
    return { status: response.status, stream: response.body, headers: passed, setCookies }
  }

  const text = await response.text()
  let parsed: unknown
  try {
    parsed = JSON.parse(text)
  } catch {
    parsed = undefined
  }
  if (response.status >= 400 || parsed === undefined) {
    const status = response.status >= 400 ? response.status : 502
    return { status, json: safeError(status, parsed), headers: passed, setCookies }
  }
  return { status: response.status, json: parsed, headers: passed, setCookies }
}
