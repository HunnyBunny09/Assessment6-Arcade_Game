import { test } from 'node:test'
import assert from 'node:assert/strict'
import { activeCrew, addIngredient, addMany, crewDone, inspectionDone, outcomeText, parseJob, scoreTone, MAX_INGREDIENTS } from '../app/utils/kitchen.ts'

const ID = 'a'.repeat(32)
const base = { id: ID, status: 'running', finished: false, progress: [], attempts: 0, redos: 0, rounds: [], usable: [], rejected: [], set_aside: [], dish: null, reason: '' }
const job = (o: object) => parseJob({ ...base, ...o })!

test('ingredients are cleaned, de-duplicated and capped like the server does', () => {
  assert.deepEqual(addIngredient([], '  Green   Beans ').list, ['green beans'])
  assert.match(addIngredient(['rice'], 'rice').error, /already/)
  assert.match(addIngredient([], 'rice123').error, /not a food name/)
  assert.match(addIngredient([], 'x').error, /not a food name/)
  assert.equal(addIngredient([], '   ').error, '')
  const full = Array.from({ length: MAX_INGREDIENTS }, (_, i) => 'item' + 'abcdefghijkl'[i])
  assert.match(addIngredient(full, 'rice').error, /12/)
  assert.deepEqual(addMany([], 'rice, eggs ,  spinach').list, ['rice', 'eggs', 'spinach'])
})

test('a reply that is not an order is rejected, and odd fields are tamed', () => {
  assert.equal(parseJob(null), null)
  assert.equal(parseJob({ id: 'nope' }), null)
  const j = job({ status: 'weird', rounds: [null, { attempt: 1, title: 'T', score: 6, comment: 'c', improvement: 'more salt' }], progress: 'x' })
  assert.equal(j.status, 'running')
  assert.equal(j.rounds.length, 1)
  assert.equal(j.rounds[0]!.improvement, 'more salt')
  assert.equal(job({ rounds: [{ attempt: 1, title: 'T', score: 6, comment: 'c' }] }).rounds[0]!.improvement, '')
  assert.deepEqual(j.progress, [])
})

test('a dish is only kept when the order was served', () => {
  const dish = { recipe: { title: 'Fried rice', ingredients: ['rice'], steps: ['cook'] }, nutrition: { calories_per_serving: 400, tip: 'add greens' }, score: 8, comment: 'nice' }
  assert.equal(job({ status: 'refused', finished: true, dish }).dish, null)
  assert.equal(job({ status: 'failed', finished: true, dish }).dish, null)
  const served = job({ status: 'served', finished: true, dish })
  assert.equal(served.dish?.title, 'Fried rice')
  assert.equal(served.dish?.calories, 400)
})

test('the busy crew member follows the service progress lines', () => {
  assert.equal(activeCrew(job({})), 'inspector')
  assert.equal(activeCrew(job({ progress: ['The pantry inspector is checking your ingredients.'] })), 'inspector')
  assert.equal(activeCrew(job({ progress: ['The pantry inspector is checking your ingredients.', 'The chef is cooking (attempt 1 of 3).'] })), 'chef')
  assert.equal(activeCrew(job({ progress: ['The chef is cooking (attempt 1 of 3).', 'The nutritionist has reviewed the recipe.'] })), 'critic')
  assert.equal(activeCrew(job({ progress: ['The food critic is tasting the dish.'] })), 'critic')
  assert.equal(activeCrew(job({ progress: ['The critic gave 5/10. Back to the kitchen.'] })), 'chef')
  assert.equal(activeCrew(job({ status: 'served', finished: true })), null)
})

test('inspection and crew progress come from real data', () => {
  assert.equal(inspectionDone(job({})), false)
  assert.equal(inspectionDone(job({ usable: ['rice'] })), true)
  assert.equal(crewDone(job({ rounds: [{ attempt: 1, title: 't', score: 6, comment: '' }] })).critic, true)
  assert.equal(crewDone(job({ rounds: [{ attempt: 1, title: 't', score: null, comment: 'Refused by the allergy check.' }] })).critic, false)
})

test('outcome words and score tones', () => {
  assert.equal(outcomeText(job({ status: 'served', finished: true, redos: 0 })), 'Served on the first attempt.')
  assert.equal(outcomeText(job({ status: 'served', finished: true, redos: 2 })), 'Served after 2 redos.')
  assert.equal(outcomeText(job({ status: 'refused', finished: true, reason: 'Allergy.' })), 'Allergy.')
  assert.match(outcomeText(job({ status: 'failed', finished: true })), /nothing was served/)
  assert.deepEqual([null, 4, 7, 9].map(scoreTone), ['none', 'bad', 'ok', 'good'])
})
