import { apiCall } from '~/composables/useApi'
import { describeProblem } from '~/utils/problems'
import { parseJob, type KitchenJob } from '~/utils/kitchen'

export type Phase = 'intro' | 'pantry' | 'cooking' | 'results'

const BASE = '/api/games/kitchen/orders'
const POLL_MS = 1500
const MAX_POLL_MS = 5 * 60 * 1000

/** The Fridge Wars screen's state. All decisions (food, allergies, score, retries, serving) are the service's. */
export function useKitchen() {
  // Only the order id, so a refresh can pick the dish back up. It is not a secret: the service checks the order
  // belongs to the signed-in player. A short-lived cookie, like the view choice (no browser storage in this app).
  const saved = useCookie<string | null>('fridge_order', { sameSite: 'strict', maxAge: 60 * 60, path: '/' })
  const keep = (id: string | null) => { saved.value = id }
  const kept = () => saved.value ?? null
  const phase = ref<Phase>('intro')
  const job = ref<KitchenJob | null>(null)
  const busy = ref(false)
  const error = ref('')
  const lostContact = ref(false)
  let timer: ReturnType<typeof setTimeout> | undefined
  let started = 0
  let misses = 0
  let stopped = false

  function stop() { clearTimeout(timer); timer = undefined }

  async function poll(id: string) {
    if (stopped) return
    const r = await apiCall<unknown>(`${BASE}/${id}`)
    if (stopped) return
    if (!r.ok) {
      if (r.problem.status === 404) { keep(null); job.value = null; phase.value = 'pantry'; error.value = 'That order is gone. Start a new one.'; return }
      misses += 1
      lostContact.value = misses >= 3
      if (r.problem.status === 401) { error.value = describeProblem(r.problem); return }
    } else {
      misses = 0; lostContact.value = false
      const parsed = parseJob(r.data)
      if (parsed) {
        job.value = parsed
        if (parsed.finished) { keep(null); phase.value = 'results'; return }
      }
    }
    if (Date.now() - started > MAX_POLL_MS) { error.value = 'The kitchen is taking too long. Check back in a moment.'; lostContact.value = true; return }
    timer = setTimeout(() => poll(id), POLL_MS)
  }

  /** Called when the screen opens: pick up an order that was cooking before a refresh. */
  async function open() {
    stopped = false
    const id = kept()
    if (!id) return
    const r = await apiCall<unknown>(`${BASE}/${id}`)
    const parsed = r.ok ? parseJob(r.data) : null
    if (!parsed) { keep(null); return }
    job.value = parsed
    if (parsed.finished) { keep(null); phase.value = 'results'; return }
    phase.value = 'cooking'; started = Date.now(); void poll(id)
  }

  async function submit(ingredients: string[], allergies: string[], servings: number) {
    if (busy.value) return
    busy.value = true; error.value = ''
    const r = await apiCall<unknown>(BASE, 'POST', { ingredients, allergies, servings })
    busy.value = false
    if (!r.ok) {
      error.value = r.problem.status === 409
        ? 'Your last dish is still cooking. Wait for it to finish, then try again.'
        : describeProblem(r.problem)
      return
    }
    const parsed = parseJob(r.data)
    if (!parsed) { error.value = 'The kitchen sent an answer this page could not read. Please try again.'; return }
    job.value = parsed; keep(parsed.id)
    phase.value = parsed.finished ? 'results' : 'cooking'
    started = Date.now(); misses = 0; lostContact.value = false
    if (!parsed.finished) void poll(parsed.id)
  }

  function retryPoll() { if (job.value && !job.value.finished) { error.value = ''; misses = 0; lostContact.value = false; started = Date.now(); void poll(job.value.id) } }
  function reset() { stop(); keep(null); job.value = null; error.value = ''; lostContact.value = false; phase.value = 'pantry' }
  function begin() { phase.value = 'pantry' }
  function explore() { phase.value = 'intro' }
  onBeforeUnmount(() => { stopped = true; stop() })

  return { phase, job, busy, error, lostContact, open, submit, retryPoll, reset, begin, explore }
}
