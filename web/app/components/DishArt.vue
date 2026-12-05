<script setup lang="ts">
// A plated dish illustration for the reveal. It is the same picture for every dish: the dish's real title,
// ingredients and score come from the service and are shown next to it.
</script>
<template>
  <svg viewBox="0 0 240 200" aria-hidden="true" class="dish">
    <defs><radialGradient id="plate" cx="0.4" cy="0.35" r="0.8"><stop offset="0" stop-color="#ffffff" /><stop offset="1" stop-color="#d9d3c8" /></radialGradient></defs>
    <ellipse cx="120" cy="170" rx="104" ry="18" fill="#000" opacity="0.35" />
    <ellipse cx="120" cy="120" rx="108" ry="58" fill="url(#plate)" /><ellipse cx="120" cy="120" rx="78" ry="38" fill="#efe9de" />
    <ellipse cx="120" cy="112" rx="56" ry="26" fill="#e8a24a" /><ellipse cx="108" cy="104" rx="26" ry="12" fill="#f4c26a" /><ellipse cx="140" cy="116" rx="22" ry="10" fill="#d58a35" />
    <g fill="#8fc43c"><ellipse cx="96" cy="96" rx="10" ry="5" transform="rotate(-20 96 96)" /><ellipse cx="146" cy="98" rx="9" ry="4.5" transform="rotate(25 146 98)" /><ellipse cx="122" cy="92" rx="8" ry="4" /></g>
    <g fill="#ff783d"><circle cx="86" cy="116" r="6" /><circle cx="156" cy="122" r="5" /><circle cx="124" cy="126" r="5" /></g>
    <path d="M120 70 q-10 -16 0 -30 t0 -24" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" opacity="0.35" class="st" />
  </svg>
</template>
<style scoped>.dish { width: 100%; display: block; } .st { animation: up 3s ease-in-out infinite; } @keyframes up { 0% { opacity: 0; transform: translateY(8px); } 50% { opacity: 0.5; } 100% { opacity: 0; transform: translateY(-12px); } }</style>
