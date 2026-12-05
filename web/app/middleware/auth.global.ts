// A convenience for the player, not the security: the gateway checks every request again.
const PUBLIC = ['/login', '/reset-password']

export default defineNuxtRouteMiddleware(async (to) => {
  const { player, checked, load } = useSession()
  if (!checked.value) await load()
  const isPublic = PUBLIC.includes(to.path)
  if (!player.value && !isPublic) {
    return navigateTo({ path: '/login', query: to.fullPath === '/' ? {} : { next: to.fullPath } })
  }
  if (player.value && to.path === '/login') return navigateTo(safeNext(to.query.next))
})
