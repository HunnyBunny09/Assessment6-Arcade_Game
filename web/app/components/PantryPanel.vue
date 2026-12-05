<script setup lang="ts">
// The control dock for the pantry stage: basket, own ingredient, allergies, servings and submit, side by side.
import { ALLERGENS, MAX_INGREDIENTS, MAX_SERVINGS } from '~/utils/kitchen'
const props = defineProps<{ busy: boolean; error: string }>()
const emit = defineEmits<{ submit: []; back: []; sound: [kind: 'add' | 'pop'] }>()
const p = usePantry()
const typed = ref('')
const over = ref(false)
const problems = computed(() => {
  const list: string[] = []
  if (!p.ingredients.value.length && !typed.value.trim()) list.push('Add at least one ingredient.')
  if (!p.servingsOk.value) list.push(`Servings: a whole number from 1 to ${MAX_SERVINGS}.`)
  return list
})
const canSubmit = computed(() => problems.value.length === 0 && !props.busy)
function addTyped() { if (typed.value.trim() && p.add(typed.value)) { typed.value = ''; emit('sound', 'add') } }
function drop(e: DragEvent) { over.value = false; const name = e.dataTransfer?.getData('text/plain'); if (name && p.add(name)) emit('sound', 'add') }
function submit() { if (typed.value.trim()) addTyped(); if (canSubmit.value) emit('submit') }
defineExpose({ add: (n: string) => { if (p.add(n)) emit('sound', 'add') } })
</script>
<template>
  <div class="dock">
    <section class="basket" :class="{ over, full: p.ingredients.value.length >= MAX_INGREDIENTS }" aria-label="Basket" @dragover.prevent="over = true" @dragleave="over = false" @drop.prevent="drop">
      <h3>Your basket <span>{{ p.ingredients.value.length }} / {{ MAX_INGREDIENTS }}</span></h3>
      <TransitionGroup tag="ul" name="chip" class="chips">
        <li v-for="i in p.ingredients.value" :key="i"><button type="button" class="chip" :aria-label="`Remove ${i}`" @click="p.remove(i); emit('sound', 'pop')">{{ i }} <span aria-hidden="true">×</span></button></li>
      </TransitionGroup>
      <p v-if="!p.ingredients.value.length" class="hint">Click or drag packs from the fridge shelves, or type your own below.</p>
      <form class="own" @submit.prevent="addTyped">
        <label for="own" class="sr-only">Type another ingredient</label>
        <input id="own" v-model="typed" maxlength="60" autocomplete="off" placeholder="Or type your own, e.g. green beans">
        <button class="btn alt" type="submit">Add</button>
      </form>
      <p v-if="p.error.value" class="err" role="alert">{{ p.error.value }}</p>
    </section>

    <fieldset class="allergy">
      <legend>Allergies <small>the kitchen will never use these</small></legend>
      <label v-for="a in ALLERGENS" :key="a" class="atoggle" :class="{ on: p.allergies.value.includes(a) }"><input type="checkbox" :checked="p.allergies.value.includes(a)" @change="p.toggleAllergy(a); emit('sound', 'pop')">{{ a }}</label>
    </fieldset>

    <section class="go">
      <div class="serv"><label for="serv">Servings</label>
        <div class="dial"><button type="button" class="btn ghost" aria-label="Fewer servings" :disabled="p.servings.value <= 1" @click="p.servings.value = Math.max(1, p.servings.value - 1)">−</button>
          <input id="serv" v-model.number="p.servings.value" type="number" min="1" :max="MAX_SERVINGS" inputmode="numeric">
          <button type="button" class="btn ghost" aria-label="More servings" :disabled="p.servings.value >= MAX_SERVINGS" @click="p.servings.value = Math.min(MAX_SERVINGS, p.servings.value + 1)">+</button></div></div>
      <StatusBanner v-if="error" kind="error" :text="error" />
      <ul v-if="problems.length" class="need"><li v-for="x in problems" :key="x">{{ x }}</li></ul>
      <button class="btn big" type="button" :disabled="!canSubmit" @click="submit">{{ busy ? 'Sending to the kitchen…' : 'Send to the Pantry Inspector' }}</button>
      <button class="btn ghost" type="button" @click="emit('back')">Back to the kitchen</button>
    </section>
  </div>
</template>
<style scoped>
.dock { display: grid; grid-template-columns: 1.5fr 1fr 0.9fr; gap: 1rem; height: 100%; min-height: 0; }
@media (max-width: 900px) { .dock { grid-template-columns: 1fr; } }
section, fieldset { min-height: 0; overflow: auto; }
h3 { margin: 0 0 0.5rem; font-size: 0.78rem; letter-spacing: 0.14em; text-transform: uppercase; color: var(--accent); display: flex; justify-content: space-between; } h3 span { color: var(--muted); letter-spacing: 0; }
.basket { border: 2px dashed #5a4636; border-radius: 16px; padding: 0.7rem 0.9rem; display: flex; flex-direction: column; gap: 0.5rem; transition: background 0.2s, border-color 0.2s; } .basket.over { background: rgba(255, 120, 61, 0.14); border-color: var(--accent); } .basket.full { border-color: var(--ok); }
.chips { list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: wrap; gap: 0.35rem; } .chip { font: inherit; font-weight: 600; font-size: 0.9rem; background: #2e2e2e; color: var(--text); border: 1px solid #444; border-radius: 999px; padding: 0.25rem 0.7rem; cursor: pointer; } .chip:hover { border-color: var(--accent); }
.chip-enter-active, .chip-leave-active { transition: all 0.25s ease; } .chip-enter-from, .chip-leave-to { opacity: 0; transform: scale(0.6); }
.hint { color: var(--muted); margin: 0; font-size: 0.9rem; } .err { color: var(--danger); margin: 0; font-size: 0.88rem; }
.own { display: flex; gap: 0.5rem; margin-top: auto; } .own input { flex: 1; min-width: 0; font: inherit; color: var(--text); background: #181818; border: 1px solid #3a3a3a; border-radius: 12px; padding: 0.5rem 0.8rem; } .own input:focus { outline: none; border-color: var(--accent); }
.allergy { border: 0; padding: 0; margin: 0; display: flex; flex-wrap: wrap; gap: 0.4rem; align-content: flex-start; } .allergy legend { font-weight: 700; margin-bottom: 0.5rem; padding: 0; font-size: 0.78rem; letter-spacing: 0.14em; text-transform: uppercase; color: var(--accent); } .allergy small { color: var(--muted); font-weight: 400; letter-spacing: 0; text-transform: none; margin-left: 0.4rem; }
.atoggle { position: relative; padding: 0.3rem 0.8rem; border-radius: 999px; background: #262626; border: 1px solid #444; cursor: pointer; text-transform: capitalize; user-select: none; font-size: 0.9rem; } .atoggle input { position: absolute; opacity: 0; inset: 0; cursor: pointer; } .atoggle.on { background: var(--accent); border-color: var(--accent); color: var(--accent-ink); font-weight: 800; } .atoggle:focus-within { outline: 3px solid var(--accent-2); outline-offset: 2px; }
.go { display: flex; flex-direction: column; gap: 0.6rem; } .serv label { font-weight: 700; display: block; margin-bottom: 0.25rem; } .dial { display: inline-flex; gap: 0.5rem; align-items: center; } .dial input { width: 4rem; text-align: center; font: inherit; font-size: 1.15rem; font-weight: 800; color: var(--text); background: #181818; border: 1px solid #3a3a3a; border-radius: 12px; padding: 0.3rem; } .dial .btn { padding: 0.3rem 0.9rem; font-size: 1.1rem; }
.need { margin: 0; padding-left: 1.1rem; color: var(--warn); font-size: 0.86rem; } .big { padding: 0.8rem 1.2rem; } .btn:disabled { background: #3a3a3a; color: #888; }
</style>
