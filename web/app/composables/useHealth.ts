import type { GameSlug } from '~/utils/games'

export type Online = 'online' | 'offline' | 'unknown'

/** Which game services answer. Display only: the real checks are in the gateway. Polls every 30 seconds. */
export function useHealth() {
  const status = useState<Record<GameSlug, Online>>('health', () => ({ mystery: 'unknown', kitchen: 'unknown', quiz: 'unknown' }))

  async function refresh() {
    try {
      // The route answers 503 with a body when something is down, so errors are not thrown.
      const res = await $fetch.raw<{ games?: Record<string, string> }>('/api/health', { ignoreResponseError: true })
      const games = res._data?.games
      if (!games) { status.value = { mystery: 'unknown', kitchen: 'unknown', quiz: 'unknown' }; return }
      const f = (k: string): Online => (games[k] === 'running' ? 'online' : games[k] ? 'offline' : 'unknown')
      status.value = { mystery: f('mystery'), kitchen: f('kitchen'), quiz: f('quiz') }
    } catch {
      status.value = { mystery: 'unknown', kitchen: 'unknown', quiz: 'unknown' }
    }
  }

  let timer: ReturnType<typeof setInterval> | undefined
  onMounted(() => { void refresh(); timer = setInterval(refresh, 30000) })
  onBeforeUnmount(() => clearInterval(timer))
  return { status, refresh }
}
