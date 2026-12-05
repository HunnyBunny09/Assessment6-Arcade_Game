// Where to go after signing in. Only a path on this site is accepted, so a crafted link cannot send the player
// to another site (an open redirect).
export function safeNext(value: unknown, fallback = '/'): string {
  const text = Array.isArray(value) ? value[0] : value
  if (typeof text !== 'string' || text.length === 0 || text.length > 200) return fallback
  if (!/^\/[A-Za-z0-9\-._~/%?=&]*$/.test(text)) return fallback
  if (text.startsWith('//')) return fallback
  if (/^\/(login|reset-password)(\/|\?|$)/.test(text)) return fallback
  return text
}
