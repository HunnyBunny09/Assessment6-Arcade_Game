import { apiCall } from '~/composables/useApi'
import type { Problem } from '~/utils/problems'

export interface Player { username: string; game_id: string }

export function useSession() {
  const player = useState<Player | null>('player', () => null)
  const checked = useState<boolean>('player-checked', () => false)

  async function load(): Promise<Player | null> {
    const r = await apiCall<Player>('/api/me')
    player.value = r.ok ? r.data : null
    checked.value = true
    return player.value
  }

  async function login(email: string, password: string): Promise<Problem | null> {
    const r = await apiCall<Player>('/api/auth/login', 'POST', { email, password })
    if (!r.ok) return r.problem
    player.value = r.data
    checked.value = true
    return null
  }

  async function register(email: string, username: string, password: string, password_again: string): Promise<Problem | null> {
    const r = await apiCall('/api/auth/register', 'POST', { email, username, password, password_again })
    if (!r.ok) return r.problem
    return await login(email, password)
  }

  async function logout(everywhere = false): Promise<void> {
    await apiCall(everywhere ? '/api/auth/logout-all' : '/api/auth/logout', 'POST', {})
    player.value = null
    await navigateTo('/login')
  }

  return { player, checked, load, login, register, logout }
}
