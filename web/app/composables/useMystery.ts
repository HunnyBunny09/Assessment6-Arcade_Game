import { apiCall, refreshOnce, type ApiResult } from '~/composables/useApi'
import { createNdjsonParser } from '~/utils/ndjson'
import { GAME_ID, asGame, type MysteryGame } from '~/utils/mystery'
import { NETWORK_PROBLEM, describeProblem, problemFrom } from '~/utils/problems'

const BASE = '/api/games/mystery/games'

/** Everything the Midnight Mansion screen does. The game service decides every outcome; this only sends moves. */
export function useMystery() {
  const route = useRoute()
  const router = useRouter()
  const game = ref<MysteryGame | null>(null)
  const loading = ref(false)
  const busy = ref(false)
  const progress = ref('')
  const live = ref('')
  const liveWho = ref('')
  const error = ref('')

  function take(data: unknown): boolean {
    const next = asGame(data)
    if (!next) { error.value = 'The game sent something unexpected. Please try again.'; return false }
    game.value = next
    return true
  }

  async function run(label: string, work: () => Promise<ApiResult<unknown>>): Promise<void> {
    if (busy.value) return
    busy.value = true; error.value = ''; progress.value = label
    try {
      const result = await work()
      if (result.ok) take(result.data)
      else error.value = describeProblem(result.problem)
    } finally { busy.value = false; progress.value = '' }
  }

  async function open(): Promise<void> {
    const id = route.query.game
    if (typeof id !== 'string' || !GAME_ID.test(id)) return
    loading.value = true
    const result = await apiCall<unknown>(`${BASE}/${id}`)
    loading.value = false
    if (result.ok) take(result.data)
    else {
      error.value = result.problem.status === 404 ? 'That case was not found. Start a new one.' : describeProblem(result.problem)
      await router.replace({ query: {} })
    }
  }

  async function start(): Promise<void> {
    await run('Opening a new case…', async () => {
      const result = await apiCall<unknown>(BASE, 'POST', {})
      const created = result.ok ? asGame(result.data) : null
      if (created) await router.replace({ query: { game: created.id } })
      return result
    })
    live.value = ''
  }

  /** ask and compare answer as a stream of lines; the text appears as it arrives. */
  async function streamed(action: 'ask' | 'compare', body: Record<string, unknown>, who: string, label: string): Promise<void> {
    if (busy.value || !game.value) return
    busy.value = true; error.value = ''; progress.value = label; live.value = ''; liveWho.value = who
    const url = `${BASE}/${game.value.id}/${action}`
    const send = () => fetch(url, {
      method: 'POST', credentials: 'same-origin', headers: { 'content-type': 'application/json', accept: 'application/x-ndjson, application/json' },
      body: JSON.stringify(body),
    })
    try {
      let response = await send()
      if (response.status === 401 && (await refreshOnce())) response = await send()
      if (!response.ok || !response.body) {
        const data = await response.json().catch(() => null)
        error.value = describeProblem(problemFrom(response.status, data, response.headers.get('retry-after'), response.headers.get('x-request-id')))
        return
      }
      const parser = createNdjsonParser()
      const reader = response.body.pipeThrough(new TextDecoderStream()).getReader()
      let finished = false
      const handle = (events: ReturnType<typeof parser.push>) => {
        for (const event of events) {
          if (event.type === 'token') live.value += event.text
          else if (event.type === 'error') error.value = event.message
          else if (event.type === 'done') finished = take(event.game)
        }
      }
      for (;;) {
        const { done, value } = await reader.read()
        if (done) break
        handle(parser.push(value))
      }
      handle(parser.flush())
      if (!finished && !error.value) error.value = 'The answer was cut off. Please try again.'
    } catch {
      error.value = describeProblem(NETWORK_PROBLEM)
    } finally {
      busy.value = false; progress.value = ''; live.value = ''
    }
  }

  const ask = (suspect: string, name: string, question: string) =>
    streamed('ask', { suspect, question }, name, `${name} is thinking…`)
  const compare = (suspects: [string, string], names: string, question: string) =>
    streamed('compare', { suspects, question }, names, 'Comparing their stories…')
  const search = (room: string) =>
    run('Searching the room…', () => apiCall(`${BASE}/${game.value?.id}/search`, 'POST', { room }))
  const files = (question: string) =>
    run('Reading the case files…', () => apiCall(`${BASE}/${game.value?.id}/files`, 'POST', { question }))
  const accuse = (suspect: string, weapon: string) =>
    run('Making your accusation…', () => apiCall(`${BASE}/${game.value?.id}/accuse`, 'POST', { suspect, weapon }))
  const confirm = (confirmed: boolean) =>
    run(confirmed ? 'Waiting for the verdict…' : 'Lowering your hand…', () => apiCall(`${BASE}/${game.value?.id}/confirm`, 'POST', { confirmed }))

  async function again(): Promise<void> {
    game.value = null
    await router.replace({ query: {} })
    await start()
  }

  return { game, loading, busy, progress, live, liveWho, error, open, start, ask, compare, search, files, accuse, confirm, again }
}
