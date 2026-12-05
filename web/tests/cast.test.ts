import { test } from 'node:test'
import assert from 'node:assert/strict'
import { CAST, CAST_IDS, MOODS, castMoods, castOf, faceFor, type StageState } from '../app/utils/cast.ts'
import type { KitchenJob } from '../app/utils/kitchen.ts'

const job = (o: Partial<KitchenJob> = {}): KitchenJob => ({
  id: 'a'.repeat(32), status: 'running', finished: false, progress: [], attempts: 1, redos: 0, rounds: [],
  usable: [], rejected: [], setAside: [], dish: null, reason: '', ...o,
})
const dish = (score: number) => ({ title: 'Stew', ingredients: ['rice'], steps: ['cook'], calories: 400, tip: 'ok', score, comment: 'fine' })
const st = (o: Partial<StageState>): StageState => ({ phase: 'intro', stage: 'inspect', speaking: null, basket: 0, job: null, scoreShown: false, ...o })

test('all five characters have a face for all eight moods', () => {
  assert.equal(MOODS.length, 8)
  for (const who of CAST_IDS) for (const mood of MOODS) {
    const f = faceFor(who, mood)
    assert.ok(f.lid >= 0 && f.lid <= 1, `${who}/${mood} lid`)
    assert.ok(f.mouth && f.arm && f.motion && f.fx, `${who}/${mood} parts`)
    assert.equal(f.browL.length, 2); assert.equal(f.pupil.length, 2)
  }
})

test('the moods look different from each other', () => {
  for (const who of CAST_IDS) {
    const looks = new Set(MOODS.map((m) => JSON.stringify(faceFor(who, m))))
    assert.equal(looks.size, MOODS.length, `${who} has eight distinct looks`)
  }
})

test('characters have their own resting faces, and four distinct colours', () => {
  const idle = (w: Parameters<typeof faceFor>[0]) => JSON.stringify(faceFor(w, 'idle'))
  assert.notEqual(idle('inspector'), idle('chef'))
  assert.notEqual(idle('critic'), idle('nutritionist'))
  assert.equal(faceFor('critic', 'idle').mouth, 'frown')
  assert.equal(faceFor('chef', 'idle').mouth, 'grin')
  assert.ok(faceFor('inspector', 'idle').lid > 0.2, 'the inspector squints')
  const four = [CAST.inspector, CAST.chef, CAST.nutritionist, CAST.critic].map((c) => c.colour)
  assert.equal(new Set(four).size, 4)
  assert.deepEqual([CAST.inspector.colourName, CAST.chef.colourName, CAST.nutritionist.colourName, CAST.critic.colourName], ['Teal', 'Warm red', 'Fresh green', 'Deep burgundy'])
})

test('only characters (not the board or the fridge) can talk', () => {
  assert.equal(castOf('chef'), 'chef'); assert.equal(castOf('host'), 'host')
  assert.equal(castOf('board'), null); assert.equal(castOf('fridge'), null); assert.equal(castOf(null), null)
})

test('the speaker always talks', () => {
  assert.equal(castMoods(st({ speaking: 'inspector' })).inspector, 'talking')
  assert.equal(castMoods(st({ phase: 'results', job: job({ status: 'served', finished: true, dish: dish(9) }), scoreShown: true, speaking: 'critic' })).critic, 'talking')
})

test('the pantry reacts to the basket', () => {
  assert.equal(castMoods(st({ phase: 'pantry', basket: 0 })).chef, 'idle')
  assert.equal(castMoods(st({ phase: 'pantry', basket: 3 })).chef, 'excited')
  assert.equal(castMoods(st({ phase: 'pantry', basket: 12 })).inspector, 'surprised')
})

test('the inspector reacts to what the service really rejected', () => {
  const clean = castMoods(st({ phase: 'cooking', stage: 'cook', job: job({ usable: ['rice'] }) }))
  const dirty = castMoods(st({ phase: 'cooking', stage: 'cook', job: job({ usable: ['rice'], rejected: ['brick'] }) }))
  assert.equal(clean.inspector, 'happy'); assert.equal(dirty.inspector, 'judging')
  assert.equal(castMoods(st({ phase: 'cooking', stage: 'inspect', job: job() })).inspector, 'thinking')
})

test('the critic judges while tasting and is disappointed after a low real score', () => {
  assert.equal(castMoods(st({ phase: 'cooking', stage: 'judge', job: job() })).critic, 'judging')
  const redo = job({ rounds: [{ attempt: 1, title: 'x', score: 4, comment: 'bad', improvement: 'more salt' }] })
  assert.equal(castMoods(st({ phase: 'cooking', stage: 'cook', job: redo })).critic, 'disappointed')
  const pass = job({ rounds: [{ attempt: 1, title: 'x', score: 8, comment: 'ok', improvement: '' }] })
  assert.notEqual(castMoods(st({ phase: 'cooking', stage: 'cook', job: pass })).critic, 'disappointed')
})

test('results: nobody celebrates before the score is shown', () => {
  const served = job({ status: 'served', finished: true, dish: dish(10) })
  const before = castMoods(st({ phase: 'results', job: served, scoreShown: false }))
  assert.equal(before.critic, 'judging'); assert.equal(before.chef, 'surprised')
  const after = castMoods(st({ phase: 'results', job: served, scoreShown: true }))
  assert.equal(after.chef, 'excited'); assert.equal(after.critic, 'happy')
})

test('results: a lower pass is calmer, a refusal is sad', () => {
  const ok = castMoods(st({ phase: 'results', job: job({ status: 'served', finished: true, dish: dish(7) }), scoreShown: true }))
  assert.equal(ok.chef, 'happy'); assert.equal(ok.host, 'happy')
  const no = castMoods(st({ phase: 'results', job: job({ status: 'refused', finished: true }), scoreShown: true }))
  assert.equal(no.critic, 'disappointed'); assert.equal(no.chef, 'disappointed'); assert.equal(no.inspector, 'judging')
})
