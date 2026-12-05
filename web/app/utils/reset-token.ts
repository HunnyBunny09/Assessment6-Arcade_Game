// The reset email links to /reset-password#token=... The token is in the URL fragment, which the browser never
// sends to any server. The page reads it, removes it from the address bar, and sends it in a POST body.
const TOKEN_SHAPE = /^[A-Za-z0-9_-]{20,100}$/

export function cleanResetToken(raw: unknown): string | null {
  if (typeof raw !== 'string') return null
  const text = raw.trim()
  return TOKEN_SHAPE.test(text) ? text : null
}

export function readResetToken(hash: string): string | null {
  if (hash.startsWith('?')) return null // a query string is never accepted
  const params = new URLSearchParams(hash.startsWith('#') ? hash.slice(1) : hash)
  const found = params.get('token')
  // No trimming here: a token from a link must already be exact.
  return found !== null && TOKEN_SHAPE.test(found) ? found : null
}
