<script setup lang="ts">
import type { Dish } from '~/utils/kitchen'
defineProps<{ dish: Dish }>()
</script>
<template>
  <article class="recipe">
    <header><p class="kicker">The dish</p><h2>{{ dish.title }}</h2></header>
    <div class="cols">
      <section><h3>Ingredients</h3><ul><li v-for="(i, n) in dish.ingredients" :key="n">{{ i }}</li></ul></section>
      <section><h3>Method</h3><ol><li v-for="(s, n) in dish.steps" :key="n">{{ s }}</li></ol></section>
    </div>
    <footer class="nutri">
      <span class="cal">{{ dish.calories }} kcal</span><span class="per">per serving</span>
      <p><strong>Dr. Olivia:</strong> {{ dish.tip }}</p>
    </footer>
  </article>
</template>
<style scoped>
.recipe { background: #f5f1ea; color: #231a12; border-radius: 20px; padding: 1.5rem 1.6rem; box-shadow: 0 20px 50px rgba(0, 0, 0, 0.45); }
.kicker { color: #c24d14; font-weight: 800; letter-spacing: 0.14em; text-transform: uppercase; font-size: 0.72rem; margin: 0; }
h2 { font-family: var(--display); font-size: 1.9rem; margin: 0.2rem 0 1rem; }
.cols { display: grid; gap: 1.5rem; grid-template-columns: 1fr 2fr; } @media (max-width: 700px) { .cols { grid-template-columns: 1fr; } }
h3 { font-size: 0.75rem; letter-spacing: 0.12em; text-transform: uppercase; color: #c24d14; margin: 0 0 0.5rem; }
ul, ol { margin: 0; padding-left: 1.2rem; } li { margin-bottom: 0.4rem; }
.nutri { margin-top: 1rem; padding-top: 0.9rem; border-top: 1px solid #d8cfc2; }
.cal { font-weight: 800; background: #231a12; color: #ffb27a; padding: 0.25rem 0.7rem; border-radius: 999px; } .per { margin-left: 0.5rem; color: #7a6a5a; }
</style>
