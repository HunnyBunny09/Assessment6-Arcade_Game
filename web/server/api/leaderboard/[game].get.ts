import { isGame } from '../../utils/paths.ts'

export default defineEventHandler((event) => {
  const game = getRouterParam(event, 'game')
  if (!isGame(game)) return fail(event, 404, { code: 'not_found', message: 'Not found.' })
  return relay(event, { method: 'GET', path: `/leaderboard/${game}` })
})
