// What the browser may ask Nuxt for. It mirrors the gateway's own allow-list (gateway/proxy.py): Nuxt refuses
// anything else before it travels any further, and the gateway checks again. There is no route that takes a score.

export const GAMES = ['mystery', 'kitchen', 'quiz'] as const
export type GameName = (typeof GAMES)[number]
export type Method = 'GET' | 'POST'

const ID = '[0-9a-f]{32}'

interface Route {
  pattern: RegExp
  method: Method
  stream: boolean
}

function route(path: string, method: Method, stream = false): Route {
  return { pattern: new RegExp('^' + path.replace('{id}', ID) + '$'), method, stream }
}

const ROUTES: Record<GameName, Route[]> = {
  mystery: [
    route('games', 'POST'),
    route('games/{id}', 'GET'),
    route('games/{id}/ask', 'POST', true),
    route('games/{id}/compare', 'POST', true),
    route('games/{id}/search', 'POST'),
    route('games/{id}/files', 'POST'),
    route('games/{id}/accuse', 'POST'),
    route('games/{id}/confirm', 'POST'),
  ],
  kitchen: [route('orders', 'POST'), route('orders/{id}', 'GET')],
  quiz: [
    route('games', 'POST'),
    route('games/{id}', 'GET'),
    route('games/{id}/answer', 'POST'),
    route('games/{id}/next', 'POST'),
  ],
}

export const AUTH_ACTIONS: Record<string, { path: string; needsBody: boolean }> = {
  register: { path: '/auth/register', needsBody: true },
  login: { path: '/auth/login', needsBody: true },
  refresh: { path: '/auth/refresh', needsBody: false },
  logout: { path: '/auth/logout', needsBody: false },
  'logout-all': { path: '/auth/logout-all', needsBody: false },
  forgot: { path: '/auth/forgot', needsBody: true },
  reset: { path: '/auth/reset', needsBody: true },
}

export const MAX_BODY_BYTES = 16384

export function isGame(name: unknown): name is GameName {
  return typeof name === 'string' && (GAMES as readonly string[]).includes(name)
}

export type GameDecision =
  | { ok: true; gatewayPath: string; method: Method; stream: boolean }
  | { ok: false; status: 404 | 405; code: string; message: string; allow?: Method }

export function decideGameRequest(method: string, game: unknown, path: unknown): GameDecision {
  const notFound: GameDecision = { ok: false, status: 404, code: 'not_found', message: 'Not found.' }
  if (!isGame(game) || typeof path !== 'string') return notFound
  const found = ROUTES[game].find((candidate) => candidate.pattern.test(path))
  if (!found) return notFound
  if (method.toUpperCase() !== found.method) {
    return {
      ok: false,
      status: 405,
      code: 'method_not_allowed',
      message: 'That action is not allowed here.',
      allow: found.method,
    }
  }
  return { ok: true, gatewayPath: `/games/${game}/${path}`, method: found.method, stream: found.stream }
}

/** Parse a request body: it must be a JSON object and small. Returns the text to forward, or an error. */
export function checkBody(raw: string | undefined | null, needsBody: boolean):
  | { ok: true; body: string | undefined }
  | { ok: false; status: 413 | 422; code: string; message: string } {
  if (!raw) {
    return needsBody
      ? { ok: false, status: 422, code: 'invalid_input', message: 'Some fields are missing or in the wrong format.' }
      : { ok: true, body: undefined }
  }
  if (new TextEncoder().encode(raw).length > MAX_BODY_BYTES) {
    return { ok: false, status: 413, code: 'too_large', message: 'That request is too large.' }
  }
  try {
    const parsed = JSON.parse(raw)
    if (typeof parsed !== 'object' || parsed === null || Array.isArray(parsed)) throw new Error('not an object')
  } catch {
    return { ok: false, status: 422, code: 'invalid_input', message: 'Some fields are missing or in the wrong format.' }
  }
  return { ok: true, body: raw }
}
