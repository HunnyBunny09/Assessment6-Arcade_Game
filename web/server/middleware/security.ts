import { isCrossSite } from '../utils/origin.ts'
import { securityHeaders } from '../utils/security-headers.ts'

const CHANGING = new Set(['POST', 'PUT', 'PATCH', 'DELETE'])

export default defineEventHandler((event) => {
  const path = event.path.split('?')[0] ?? ''
  const forwardedProto = getHeader(event, 'x-forwarded-proto')
  const secure = forwardedProto === 'https' || getRequestProtocol(event) === 'https'
  setResponseHeaders(event, securityHeaders({ dev: import.meta.dev, secure }))

  if (!path.startsWith('/api/')) return
  setResponseHeader(event, 'cache-control', 'no-store')
  if (!CHANGING.has(event.method)) return

  const crossSite = isCrossSite({
    origin: getHeader(event, 'origin'),
    host: getHeader(event, 'host'),
    forwardedHost: getHeader(event, 'x-forwarded-host'),
    secFetchSite: getHeader(event, 'sec-fetch-site'),
  })
  if (crossSite) {
    setResponseStatus(event, 403)
    return { code: 'forbidden', message: 'That request came from another site.' }
  }
  const type = getHeader(event, 'content-type') ?? ''
  const hasBody = Number(getHeader(event, 'content-length') ?? 0) > 0
  if (hasBody && !type.toLowerCase().startsWith('application/json')) {
    setResponseStatus(event, 415)
    return { code: 'invalid_input', message: 'Send JSON.' }
  }
})
