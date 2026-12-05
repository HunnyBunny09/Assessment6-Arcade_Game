import { decideGameRequest } from '../../../utils/paths.ts'

// One route for every game call. The path and method must be on the allow-list; there is no route for a score.
export default defineEventHandler(async (event) => {
  const decision = decideGameRequest(event.method, getRouterParam(event, 'game'), getRouterParam(event, 'path'))
  if (!decision.ok) {
    return fail(event, decision.status, { code: decision.code, message: decision.message }, decision.allow)
  }
  let body: string | undefined
  if (decision.method === 'POST') {
    const checked = await readJsonBody(event, false)
    if (!checked.ok) return fail(event, checked.status, { code: checked.code, message: checked.message })
    body = checked.body ?? '{}'
  }
  return relay(event, { method: decision.method, path: decision.gatewayPath, body, stream: decision.stream })
})
