import { MAX_SERVINGS, addMany } from '~/utils/kitchen'

/** The player's basket, allergies and servings. Kept in shared state so the fridge panel and the scene agree. */
export function usePantry() {
  const ingredients = useState<string[]>('pantry-ingredients', () => [])
  const allergies = useState<string[]>('pantry-allergies', () => [])
  const servings = useState<number>('pantry-servings', () => 2)
  const error = ref('')

  function add(typed: string): boolean {
    const r = addMany(ingredients.value, typed)
    ingredients.value = r.list
    error.value = r.error
    return !r.error
  }
  const remove = (name: string) => { ingredients.value = ingredients.value.filter((i) => i !== name); error.value = '' }
  const toggleAllergy = (a: string) => { allergies.value = allergies.value.includes(a) ? allergies.value.filter((x) => x !== a) : [...allergies.value, a] }
  const servingsOk = computed(() => Number.isInteger(servings.value) && servings.value >= 1 && servings.value <= MAX_SERVINGS)
  const clear = () => { ingredients.value = []; allergies.value = []; servings.value = 2; error.value = '' }
  return { ingredients, allergies, servings, error, servingsOk, add, remove, toggleAllergy, clear }
}
