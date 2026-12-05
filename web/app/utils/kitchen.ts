// Fridge Wars helpers. DISPLAY ONLY: the kitchen service (Python) decides what is food, what is safe,
// the score, the retries and whether a dish is served. Nothing here changes an outcome.

// These mirror kitchen/rules.py so the page can warn early. The server checks again.
export const PASS_SCORE = 7
export const MAX_ATTEMPTS = 3
export const MAX_INGREDIENTS = 12
export const MAX_SERVINGS = 8
export const ALLERGENS = ['peanut', 'dairy', 'egg', 'gluten', 'soy', 'shellfish', 'fish', 'tree nut', 'sesame'] as const
const INGREDIENT_PATTERN = /^[a-z][a-z' -]{0,28}[a-z]$/

/** Turn typed text into one ingredient, or say why not. Several at once ("rice, eggs") are split by the caller. */
export function addIngredient(list: string[], typed: string): { list: string[]; error: string } {
  const item = typed.toLowerCase().replace(/\s+/g, ' ').trim()
  if (!item) return { list, error: '' }
  if (list.length >= MAX_INGREDIENTS) return { list, error: `The pantry holds ${MAX_INGREDIENTS} ingredients at most.` }
  if (!INGREDIENT_PATTERN.test(item)) return { list, error: `"${typed.trim().slice(0, 30)}" is not a food name. Use letters only, like "rice" or "green beans".` }
  if (list.includes(item)) return { list, error: `${item} is already in the pantry.` }
  return { list: [...list, item], error: '' }
}

export function addMany(list: string[], typed: string): { list: string[]; error: string } {
  let current = list
  let error = ''
  for (const part of typed.split(',')) {
    const r = addIngredient(current, part)
    current = r.list
    if (r.error) error = r.error
  }
  return { list: current, error }
}

// ---- what the service sends back for GET /orders/<id> (kitchen/jobs.py view) ----
export interface Round { attempt: number; title: string; score: number | null; comment: string; improvement: string }
export interface Dish {
  title: string; ingredients: string[]; steps: string[]
  calories: number; tip: string; score: number; comment: string
}
export type JobStatus = 'running' | 'served' | 'refused' | 'failed'
export interface KitchenJob {
  id: string; status: JobStatus; finished: boolean; progress: string[]
  attempts: number; redos: number; rounds: Round[]
  usable: string[]; rejected: string[]; setAside: string[]
  dish: Dish | null; reason: string
}

const isObj = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null
const str = (v: unknown, max = 600) => (typeof v === 'string' ? v.slice(0, max) : '')
const strs = (v: unknown, max = 40) => (Array.isArray(v) ? v.filter((x): x is string => typeof x === 'string').slice(0, max).map((x) => x.slice(0, 400)) : [])
const int = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? Math.trunc(v) : 0)

function dishFrom(raw: unknown): Dish | null {
  if (!isObj(raw)) return null
  const recipe = isObj(raw.recipe) ? raw.recipe : {}
  const nutrition = isObj(raw.nutrition) ? raw.nutrition : {}
  const title = str(recipe.title, 120)
  if (!title) return null
  return {
    title, ingredients: strs(recipe.ingredients), steps: strs(recipe.steps),
    calories: int(nutrition.calories_per_serving), tip: str(nutrition.tip), score: int(raw.score), comment: str(raw.comment),
  }
}

/** Read the service's reply defensively. Returns null if it is not an order at all. */
export function parseJob(data: unknown): KitchenJob | null {
  if (!isObj(data) || typeof data.id !== 'string' || !/^[0-9a-f]{32}$/.test(data.id)) return null
  const status: JobStatus = data.status === 'served' || data.status === 'refused' || data.status === 'failed' ? data.status : 'running'
  const rounds: Round[] = (Array.isArray(data.rounds) ? data.rounds : []).filter(isObj).slice(0, MAX_ATTEMPTS).map((r) => ({
    attempt: int(r.attempt), title: str(r.title, 120), score: typeof r.score === 'number' ? int(r.score) : null, comment: str(r.comment), improvement: str(r.improvement, 320),
  }))
  return {
    id: data.id, status, finished: status !== 'running', progress: strs(data.progress, 60),
    attempts: int(data.attempts), redos: int(data.redos), rounds,
    usable: strs(data.usable), rejected: strs(data.rejected), setAside: strs(data.set_aside),
    dish: status === 'served' ? dishFrom(data.dish) : null, reason: str(data.reason, 300),
  }
}

// ---- which crew member is busy, read from the service's own progress lines (kitchen/flow.py) ----
export type Crew = 'inspector' | 'chef' | 'nutritionist' | 'critic'

export function activeCrew(job: KitchenJob): Crew | null {
  if (job.finished) return null
  const last = job.progress[job.progress.length - 1] ?? ''
  if (/pantry inspector/i.test(last) || /set aside/i.test(last)) return job.progress.some((l) => /chef is cooking/i.test(l)) ? 'chef' : 'inspector'
  if (/nutritionist/i.test(last)) return 'critic'
  if (/critic is tasting/i.test(last)) return 'critic'
  if (/chef is cooking/i.test(last) || /back to the kitchen/i.test(last)) return 'chef'
  return job.progress.length === 0 ? 'inspector' : 'chef'
}

/** True once the inspector has reported (the lists are filled in or the chef has started). */
export function inspectionDone(job: KitchenJob): boolean {
  return job.finished || job.usable.length > 0 || job.rejected.length > 0 || job.setAside.length > 0 || job.progress.some((l) => /chef is cooking/i.test(l))
}

export function crewDone(job: KitchenJob): Record<Crew, boolean> {
  return {
    inspector: inspectionDone(job),
    chef: job.progress.some((l) => /nutritionist has reviewed/i.test(l)),
    nutritionist: job.progress.some((l) => /nutritionist has reviewed/i.test(l)),
    critic: job.rounds.some((r) => r.score !== null),
  }
}

export function passed(score: number | null): boolean { return score !== null && score >= PASS_SCORE }

/** One plain sentence for the outcome. The service's `reason` is used for refusals. */
export function outcomeText(job: KitchenJob): string {
  if (job.status === 'served') return job.redos > 0 ? `Served after ${job.redos} redo${job.redos === 1 ? '' : 's'}.` : 'Served on the first attempt.'
  if (job.status === 'failed') return job.reason || 'The kitchen had a problem and nothing was served.'
  if (job.status === 'refused') return job.reason || 'No dish was served.'
  return ''
}

export function scoreTone(score: number | null): 'bad' | 'ok' | 'good' | 'none' {
  if (score === null) return 'none'
  return score >= 9 ? 'good' : score >= PASS_SCORE ? 'ok' : 'bad'
}
