<script setup lang="ts">
// A pantry that fills as ingredients are added: one jar per ingredient (12 slots). Mirrors what the player typed.
defineProps<{ items: string[]; max: number }>()
const colors = ['#ff783d', '#b7e65a', '#f5d24a', '#e8e0d0', '#c0392b', '#8a5a3a']
</script>
<template>
  <div class="shelf" role="img" :aria-label="`Pantry: ${items.length} of ${max} jars filled`">
    <div v-for="n in max" :key="n" class="jar" :class="{ full: n <= items.length }">
      <span v-if="n <= items.length" class="fill" :style="{ background: colors[(n - 1) % colors.length] }" />
      <span v-if="n <= items.length" class="lbl">{{ items[n - 1] }}</span>
    </div>
  </div>
</template>
<style scoped>
.shelf { display: grid; grid-template-columns: repeat(4, 1fr); gap: 0.6rem; padding: 0.9rem; border-radius: 14px; background: linear-gradient(#2b2018, #1f1812); box-shadow: inset 0 0 0 1px #3a2c20; }
.jar { position: relative; aspect-ratio: 1 / 1.15; border-radius: 8px 8px 12px 12px; border: 1.5px dashed #4a3a2c; display: grid; place-items: end center; overflow: hidden; transition: border-color 0.3s; }
.jar.full { border: 1.5px solid #6a5848; background: rgba(255, 255, 255, 0.04); animation: drop 0.35s ease-out; }
.fill { position: absolute; inset: 40% 0 0 0; opacity: 0.85; }
.lbl { position: relative; z-index: 1; font-size: 0.68rem; font-weight: 700; text-align: center; padding: 0.15rem 0.2rem; color: #fff; text-shadow: 0 1px 2px #000; word-break: break-word; line-height: 1.1; }
@keyframes drop { from { transform: translateY(-10px); opacity: 0; } to { transform: none; opacity: 1; } }
</style>
