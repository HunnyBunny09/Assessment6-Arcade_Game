<script setup lang="ts">
// The five shelves inside the open fridge. Every item is only a SUGGESTION to click or drag into the basket:
// the player can still type anything, and the kitchen service decides what is food.
import { MAX_INGREDIENTS } from '~/utils/kitchen'
import { SHELVES } from '~/utils/pantry'
const props = defineProps<{ basket: string[] }>()
const emit = defineEmits<{ add: [name: string] }>()
const full = computed(() => props.basket.length >= MAX_INGREDIENTS)
const tone: Record<string, string> = { veg: '#5cb83a', protein: '#e0705a', dairy: '#f1e3b5', grain: '#d9a85a', staple: '#e8a24a' }
function drag(e: DragEvent, name: string) { e.dataTransfer?.setData('text/plain', name); if (e.dataTransfer) e.dataTransfer.effectAllowed = 'copy' }
</script>
<template>
  <div class="fr" role="group" aria-label="Fridge shelves">
    <div v-for="s in SHELVES" :key="s.id" class="row" :style="{ '--c': tone[s.id] }">
      <h3>{{ s.name }}</h3>
      <ul>
        <li v-for="item in s.items" :key="item">
          <button type="button" class="pack" draggable="true" :class="{ in: basket.includes(item) }" :disabled="full || basket.includes(item)" :aria-label="`Add ${item} to the basket`" @click="emit('add', item)" @dragstart="drag($event, item)">
            <span class="lid" /><span class="name">{{ item }}</span><span v-if="basket.includes(item)" class="tick" aria-hidden="true">✓</span>
          </button>
        </li>
      </ul>
    </div>
  </div>
</template>
<style scoped>
.fr { height: 100%; display: grid; grid-template-rows: repeat(5, 1fr); }
.row { position: relative; display: flex; align-items: flex-end; gap: 1cqw; padding: 0 1cqw 0.5cqw; min-height: 0; }
h3 { flex: none; width: 7.6cqw; margin: 0 0 0.9cqw; font-size: 0.95cqw; font-weight: 800; letter-spacing: 0.04em; text-transform: uppercase; color: #fff; background: #1c3340; padding: 0.4cqw 0.6cqw; border-radius: 0.8cqw; text-align: center; line-height: 1.15; }
ul { list-style: none; margin: 0; padding: 0; display: flex; flex-wrap: nowrap; gap: 0.6cqw; align-items: flex-end; flex: 1; min-width: 0; }
li { flex: 0 1 7cqw; min-width: 5.4cqw; }
.pack { position: relative; font: inherit; cursor: grab; border: 0.2cqw solid #1c0f12; background: var(--c); color: #1c0f12; border-radius: 0.9cqw 0.9cqw 1.2cqw 1.2cqw; padding: 1.5cqw 0.4cqw 0.55cqw; width: 100%; min-width: 0; box-shadow: inset -0.5cqw -0.5cqw 0 rgba(0, 0, 0, 0.13), 0 0.25cqw 0 rgba(0, 0, 0, 0.3); transition: transform 0.15s; }
.lid { position: absolute; left: 20%; right: 20%; top: -0.9cqw; height: 1cqw; background: #c9ced6; border: 0.2cqw solid #1c0f12; border-radius: 0.4cqw; }
.name { display: block; font-size: 0.86cqw; overflow-wrap: normal; font-weight: 800; text-transform: capitalize; text-align: center; line-height: 1.1; }
.pack:hover:not(:disabled) { transform: translateY(-0.6cqw) rotate(-2deg); } .pack:focus-visible { outline: 0.3cqw solid #fff; outline-offset: 0.2cqw; }
.pack:disabled { cursor: default; } .pack.in { opacity: 0.45; filter: saturate(0.5); } .pack:disabled:not(.in) { opacity: 0.5; }
.tick { position: absolute; right: -0.4cqw; top: -0.6cqw; background: #fff; border: 0.2cqw solid #1c0f12; border-radius: 50%; width: 1.5cqw; height: 1.5cqw; display: grid; place-items: center; font-size: 0.95cqw; font-weight: 900; }
@media (prefers-reduced-motion: reduce) { .pack { transition: none; } }
</style>
