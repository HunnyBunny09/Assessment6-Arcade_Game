<script setup lang="ts">
import type { GameSlug } from '~/utils/games'
import { BOARD_COLUMNS, medal, youOutsideTop, type Board } from '~/utils/leaderboard'
const props = defineProps<{ game: GameSlug; board: Board }>()
const cols = computed(() => BOARD_COLUMNS[props.game].labels)
const isYou = (id: string) => props.board.you?.game_id === id
const outside = computed(() => youOutsideTop(props.board))
</script>
<template>
  <div>
    <p class="rule"><strong class="pixel">RANKING</strong> {{ board.rule }}</p>
    <p v-if="!board.top.length" class="empty">No scores yet. Finish a game to take the first spot.</p>
    <div v-else class="wrap">
      <table>
        <caption class="sr-only">Top 10 players</caption>
        <thead><tr><th scope="col">#</th><th scope="col">Player</th><th scope="col">Game ID</th><th scope="col" class="n">{{ cols[0] }}</th><th scope="col" class="n">{{ cols[1] }}</th></tr></thead>
        <tbody>
          <tr v-for="r in board.top" :key="r.game_id" :class="{ you: isYou(r.game_id) }">
            <td class="rank pixel">{{ medal(r.rank) || r.rank }}</td>
            <td>{{ r.username }}<span v-if="isYou(r.game_id)" class="tagyou pixel">YOU</span></td>
            <td class="gid">{{ r.game_id.slice(0, 8) }}</td>
            <td class="n">{{ r.first }}</td><td class="n">{{ r.second }}</td>
          </tr>
          <tr v-if="outside && board.you" class="you sep">
            <td class="rank pixel">{{ board.you.rank }}</td>
            <td>{{ board.you.username }}<span class="tagyou pixel">YOU</span></td>
            <td class="gid">{{ board.you.game_id.slice(0, 8) }}</td>
            <td class="n">{{ board.you.first }}</td><td class="n">{{ board.you.second }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <p v-if="!board.you" class="note">You are not on this board yet.</p>
  </div>
</template>
<style scoped>
.rule { color: var(--muted); margin: 0 0 1rem; }
.rule strong { color: var(--accent-3); font-size: 0.55rem; margin-right: 0.5rem; }
.wrap { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; background: #07031a; border: 3px solid var(--line); }
th, td { padding: 0.65rem 0.8rem; text-align: left; border-bottom: 1px solid var(--line); }
th { font-family: var(--pixel); font-size: 0.55rem; color: var(--accent-2); background: var(--surface-2); }
.n { text-align: right; font-variant-numeric: tabular-nums; }
.rank { width: 3.5rem; color: var(--accent-3); font-size: 0.7rem; }
.gid { font-family: var(--mono); color: var(--muted); font-size: 0.85rem; }
tr.you { background: color-mix(in srgb, var(--accent) 22%, transparent); }
tr.sep td { border-top: 3px dashed var(--line); }
.tagyou { margin-left: 0.5rem; font-size: 0.45rem; background: var(--accent-3); color: var(--accent-ink); padding: 0.2rem 0.3rem; }
.empty, .note { color: var(--muted); }
</style>
