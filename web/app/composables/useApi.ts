import { NETWORK_PROBLEM, problemFrom, type Problem } from '~/utils/problems'

export type ApiResult<T> = { ok: true; data: T } | { ok: false; problem: Problem }

let refreshing: Promise<boolean> | null = null

async function rawCall(path: string, method: string, body?: unknown) {
  return await $fetch.raw(path, {
    method: method as 'GET' | 'POST',
    body: body as Record<string, unknown> | undefined,
    credentials: 'same-origin',
    ignoreResponseError: true,
  })
}

/** One refresh at a time, however many calls got a 401 together. */
export function refreshOnce(): Promise<boolean> {
  refreshing ??= rawCall('/api/auth/refresh', 'POST', {})
    .then((r) => r.status >= 200 && r.status < 300)
    .catch(() => false)
    .finally(() => { refreshing = null })
  return refreshing
}

/** The only way pages talk to the server: same-origin /api calls. Cookies are HttpOnly, so no token is touched here. */
export async function apiCall<T>(path: string, method: 'GET' | 'POST' = 'GET', body?: unknown): Promise<ApiResult<T>> {
  try {
    let res = await rawCall(path, method, body)
    if (res.status === 401 && !path.startsWith('/api/auth/') && (await refreshOnce())) {
      res = await rawCall(path, method, body)
    }
    if (res.status >= 200 && res.status < 300) return { ok: true, data: res._data as T }
    return { ok: false, problem: problemFrom(res.status, res._data, res.headers.get('retry-after'), res.headers.get('x-request-id')) }
  } catch {
    return { ok: false, problem: NETWORK_PROBLEM }
  }
}

export function useApi() {
  return { call: apiCall }
}
