// One shape for every failure the page can show, and the words for it.
export interface Problem {
  status: number
  code: string
  message: string
  retryAfter?: number
  requestId?: string
}

export const NETWORK_PROBLEM: Problem = {
  status: 0,
  code: 'network',
  message: "Can't reach the arcade. Check your connection and try again.",
}

function genericMessage(status: number): string {
  if (status === 401) return 'Please sign in again.'
  if (status === 404) return 'Not found.'
  if (status === 429) return 'Too many requests. Please wait a moment.'
  if (status >= 500) return 'Something went wrong. Please try again.'
  return 'That did not work. Please try again.'
}

/** "Try again in 42 seconds." The server's Retry-After header decides the number. */
export function retryText(seconds: number): string {
  const s = Math.max(1, Math.ceil(seconds))
  if (s < 90) return `Try again in ${s} second${s === 1 ? '' : 's'}.`
  const minutes = Math.ceil(s / 60)
  if (minutes < 90) return `Try again in ${minutes} minutes.`
  const hours = Math.ceil(minutes / 60)
  return `Try again in ${hours} hour${hours === 1 ? '' : 's'}.`
}

export function problemFrom(
  status: number,
  data: unknown,
  retryAfterHeader?: string | null,
  requestId?: string | null,
): Problem {
  const body = typeof data === 'object' && data !== null ? (data as Record<string, unknown>) : {}
  const code = typeof body.code === 'string' && /^[a-z_]{1,40}$/.test(body.code) ? body.code : 'error'
  const message =
    typeof body.message === 'string' && body.message.length > 0 && body.message.length <= 300
      ? body.message
      : genericMessage(status)
  const problem: Problem = { status, code, message }
  const wait = Number.parseInt(retryAfterHeader ?? '', 10)
  if (Number.isFinite(wait) && wait > 0) problem.retryAfter = wait
  if (requestId && /^req_[0-9a-f]{12}$/.test(requestId)) problem.requestId = requestId
  return problem
}

export function describeProblem(problem: Problem): string {
  let text = problem.message
  if (problem.retryAfter) text += ` ${retryText(problem.retryAfter)}`
  if (problem.status >= 500 && problem.requestId) text += ` (Reference ${problem.requestId})`
  return text
}
