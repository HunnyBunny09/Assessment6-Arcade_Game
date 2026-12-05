// Glue between a Nuxt route and the gateway client. Every route answers in the gateway's own shape:
// success is the gateway's JSON, failure is {code, message}.
import type { H3Event } from 'h3'
import {
  appendResponseHeader,
  getHeader,
  getRequestIP,
  readRawBody,
  sendStream,
  setResponseHeader,
  setResponseStatus,
} from 'h3'
import { GatewayDown, callGateway, genericError } from './gateway-client.ts'
import type { ApiError } from './gateway-client.ts'
import { checkBody } from './paths.ts'

export function fail(event: H3Event, status: number, error: ApiError, allow?: string): ApiError {
  setResponseStatus(event, status)
  if (allow) setResponseHeader(event, 'allow', allow)
  return error
}

export async function readJsonBody(event: H3Event, needsBody: boolean) {
  const raw = await readRawBody(event, 'utf8')
  return checkBody(raw, needsBody)
}

export async function relay(
  event: H3Event,
  options: { method: 'GET' | 'POST'; path: string; body?: string; stream?: boolean },
) {
  const config = useRuntimeConfig(event)
  try {
    const reply = await callGateway({
      baseUrl: String(config.gatewayUrl),
      method: options.method,
      path: options.path,
      body: options.body,
      stream: options.stream,
      cookieHeader: getHeader(event, 'cookie'),
      clientIp: getRequestIP(event),
    })
    setResponseStatus(event, reply.status)
    for (const [name, value] of Object.entries(reply.headers)) setResponseHeader(event, name, value)
    for (const cookie of reply.setCookies) appendResponseHeader(event, 'set-cookie', cookie)
    if (reply.stream) {
      setResponseHeader(event, 'content-type', 'application/x-ndjson')
      return sendStream(event, reply.stream)
    }
    return reply.json
  } catch (error) {
    if (error instanceof GatewayDown) {
      return fail(event, 503, { code: 'gateway_unavailable', message: 'The arcade is not answering. Please try again.' })
    }
    return fail(event, 500, genericError(500))
  }
}
