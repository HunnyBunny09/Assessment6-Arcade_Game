// Session cookies between the browser, Nuxt and the gateway.
// The gateway sets the refresh cookie for the path /auth. The browser only talks to Nuxt at /api/..., so Nuxt
// rewrites that one path to /api/auth. Everything else about the cookie (HttpOnly, Secure, SameSite, Max-Age)
// passes through exactly as the gateway set it.

export const ACCESS_COOKIE = 'arcade_access'
export const REFRESH_COOKIE = 'arcade_refresh'
export const COOKIE_NAMES: readonly string[] = [ACCESS_COOKIE, REFRESH_COOKIE]
export const GATEWAY_REFRESH_PATH = '/auth'
export const BROWSER_REFRESH_PATH = '/api/auth'

const SAFE_VALUE = /^[A-Za-z0-9._~+/=-]*$/

/** From the browser's Cookie header keep only our two session cookies (never forward anything else). */
export function pickCookies(header: string | undefined | null): string {
  if (!header) return ''
  const kept: string[] = []
  for (const part of header.split(';')) {
    const index = part.indexOf('=')
    if (index < 1) continue
    const name = part.slice(0, index).trim()
    const value = part.slice(index + 1).trim()
    if (COOKIE_NAMES.includes(name) && SAFE_VALUE.test(value)) kept.push(`${name}=${value}`)
  }
  return kept.join('; ')
}

/** Rewrite one Set-Cookie line from the gateway for the browser. Returns null for a cookie we do not own. */
export function rewriteSetCookie(raw: string): string | null {
  const parts = raw.split(';').map((piece) => piece.trim()).filter(Boolean)
  const first = parts.shift()
  if (!first) return null
  const name = first.slice(0, first.indexOf('=')).trim()
  if (!COOKIE_NAMES.includes(name)) return null
  const attributes: string[] = []
  let httpOnly = false
  for (const piece of parts) {
    const key = piece.split('=')[0]!.trim().toLowerCase()
    if (key === 'domain') continue
    if (key === 'httponly') httpOnly = true
    if (key === 'path' && piece.slice(piece.indexOf('=') + 1).trim() === GATEWAY_REFRESH_PATH) {
      attributes.push(`Path=${BROWSER_REFRESH_PATH}`)
      continue
    }
    attributes.push(piece)
  }
  if (!httpOnly) attributes.push('HttpOnly')
  return [first, ...attributes].join('; ')
}
