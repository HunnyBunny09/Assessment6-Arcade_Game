import { apiCall } from '~/composables/useApi'
import type { GameSlug } from '~/utils/games'
import { describeProblem } from '~/utils/problems'
import { parseBoard, type Board } from '~/utils/leaderboard'

/** Reads one game's board through the Nuxt route. There is no way to send a score from here. */
export function useLeaderboard(game: GameSlug) {
  const board = ref<Board | null>(null)
  const loading = ref(false)
  const error = ref('')

  async function load() {
    loading.value = true; error.value = ''
    const r = await apiCall<unknown>(`/api/leaderboard/${game}`)
    if (r.ok) board.value = parseBoard(game, r.data)
    else error.value = describeProblem(r.problem)
    loading.value = false
  }
  return { board, loading, error, load }
}
