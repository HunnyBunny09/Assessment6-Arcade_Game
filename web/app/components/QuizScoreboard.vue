<script setup lang="ts">
import { NAMES, standings, type Player, type Score } from '~/utils/quiz'
// Ranking from the service's own scoreboard. `gain` is points gained in the round that just closed (board minus previous board).
const props = defineProps<{ board: Score[]; gain?: Partial<Record<Player, number>> | null; winners?: Player[] }>()
const rows = computed(() => standings(props.board))
</script>
<template>
  <ol class="sb" aria-label="Scoreboard">
    <TransitionGroup name="rank">
      <li v-for="r in rows" :key="r.player" :class="[r.player, { me: r.player === 'you', win: winners?.includes(r.player) }]">
        <span class="place">{{ r.place }}</span>
        <span class="who">{{ NAMES[r.player] }}</span>
        <span v-if="gain && gain[r.player]" class="gain">+{{ gain[r.player] }}</span>
        <span class="pts">{{ r.points }}</span>
      </li>
    </TransitionGroup>
  </ol>
</template>
<style scoped>
.sb { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.5rem; }
li { display: grid; grid-template-columns: 2rem 1fr auto auto; gap: 0.8rem; align-items: center; padding: 0.65rem 1rem; border-radius: 14px; background: #1b1a47; border: 1px solid transparent; }
li.me { border-color: var(--accent-2); background: #162a52; } li.win { border-color: var(--accent-3); box-shadow: 0 0 22px rgba(255, 216, 77, 0.35); }
.place { width: 1.8rem; height: 1.8rem; border-radius: 50%; display: grid; place-items: center; background: #2a2870; font-weight: 800; }
.who { font-weight: 700; } .pts { font-weight: 800; font-size: 1.25rem; font-variant-numeric: tabular-nums; min-width: 2.5ch; text-align: right; }
.gain { color: var(--ok); font-weight: 800; animation: pop 0.5s ease; }
.rank-move { transition: transform 0.5s ease; } @keyframes pop { from { transform: scale(1.8); opacity: 0; } to { transform: none; opacity: 1; } }
</style>
