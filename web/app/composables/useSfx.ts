/** Tiny sound effects made with the browser's own audio (no files). Off until the player's first click, and mutable. */
export function useSfx() {
  const muted = useCookie<boolean>('arcade_muted', { default: () => false, sameSite: 'lax', maxAge: 60 * 60 * 24 * 365 })
  let ctx: AudioContext | null = null

  function tone(freq: number, ms: number, type: OscillatorType = 'sine', gain = 0.06, delay = 0) {
    if (muted.value || !import.meta.client) return
    try {
      ctx ??= new (window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext)()
      const start = ctx.currentTime + delay
      const osc = ctx.createOscillator()
      const amp = ctx.createGain()
      osc.type = type; osc.frequency.value = freq
      amp.gain.setValueAtTime(gain, start)
      amp.gain.exponentialRampToValueAtTime(0.0001, start + ms / 1000)
      osc.connect(amp).connect(ctx.destination)
      osc.start(start); osc.stop(start + ms / 1000 + 0.02)
    } catch { /* no audio available: the game works the same without it */ }
  }
  const pop = () => tone(520, 90, 'triangle')
  const add = () => { tone(440, 80, 'triangle'); tone(660, 110, 'triangle', 0.06, 0.07) }
  const tick = () => tone(880, 60, 'square', 0.03)
  const good = () => { tone(523, 140, 'triangle'); tone(659, 140, 'triangle', 0.06, 0.12); tone(784, 260, 'triangle', 0.06, 0.24) }
  const bad = () => { tone(220, 260, 'sawtooth', 0.05); tone(165, 360, 'sawtooth', 0.05, 0.18) }
  const lock = () => { tone(180, 120, 'square', 0.05); tone(360, 90, 'triangle', 0.06, 0.1) }
  const toggle = () => { muted.value = !muted.value }
  return { muted, pop, add, tick, good, bad, lock, toggle }
}
