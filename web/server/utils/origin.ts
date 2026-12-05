// Same-origin check for calls that change something. Browsers always send Origin or Sec-Fetch-Site on a POST,
// so a page on another site (or another port) cannot make the player's browser call these routes.

export interface OriginFacts {
  origin?: string | null
  host?: string | null
  forwardedHost?: string | null
  secFetchSite?: string | null
}

export function isCrossSite(facts: OriginFacts): boolean {
  const site = facts.secFetchSite?.toLowerCase()
  if (site) return site !== 'same-origin' && site !== 'none'
  if (facts.origin) {
    try {
      const wanted = (facts.forwardedHost || facts.host || '').toLowerCase()
      return new URL(facts.origin).host.toLowerCase() !== wanted
    } catch {
      return true
    }
  }
  return false // not a browser (curl, tests): it carries no cookies of a signed-in browser session
}
