import { AUTH_ACTIONS } from '../../utils/paths.ts'

// register, login, refresh, logout, logout-all, forgot, reset. Anything else is not found.
export default defineEventHandler(async (event) => {
  const name = getRouterParam(event, 'action') ?? ''
  const action = Object.hasOwn(AUTH_ACTIONS, name) ? AUTH_ACTIONS[name] : undefined
  if (!action) return fail(event, 404, { code: 'not_found', message: 'Not found.' })
  const body = await readJsonBody(event, action.needsBody)
  if (!body.ok) return fail(event, body.status, { code: body.code, message: body.message })
  return relay(event, { method: 'POST', path: action.path, body: action.needsBody ? body.body : undefined })
})
