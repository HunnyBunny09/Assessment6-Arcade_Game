/** Rain and distant thunder made with the browser's own audio (no sound files). Starts on the player's first key or click. */
export function useStorm() {
  const muted = useCookie<boolean>('arcade_muted', { default: () => false, sameSite: 'lax', maxAge: 60 * 60 * 24 * 365 })
  let ctx: AudioContext | null = null
  let master: GainNode | null = null
  let thunderTimer: ReturnType<typeof setTimeout> | undefined
  let started = false

  const noise = (c: AudioContext, seconds: number) => {
    const buf = c.createBuffer(1, c.sampleRate * seconds, c.sampleRate)
    const data = buf.getChannelData(0)
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1
    return buf
  }
  function thunder() {
    if (!ctx || !master) return
    const src = ctx.createBufferSource(); src.buffer = noise(ctx, 3)
    const low = ctx.createBiquadFilter(); low.type = 'lowpass'; low.frequency.value = 220
    const amp = ctx.createGain(); const now = ctx.currentTime
    amp.gain.setValueAtTime(0.0001, now); amp.gain.exponentialRampToValueAtTime(0.5, now + 0.15); amp.gain.exponentialRampToValueAtTime(0.0001, now + 2.8)
    src.connect(low).connect(amp).connect(master); src.start()
    thunderTimer = setTimeout(thunder, 14000 + Math.random() * 16000)
  }
  function start() {
    if (started || !import.meta.client) return
    try {
      ctx = new (window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext)()
      master = ctx.createGain(); master.gain.value = muted.value ? 0 : 0.5; master.connect(ctx.destination)
      const rain = ctx.createBufferSource(); rain.buffer = noise(ctx, 4); rain.loop = true
      const band = ctx.createBiquadFilter(); band.type = 'bandpass'; band.frequency.value = 1800; band.Q.value = 0.4
      const amp = ctx.createGain(); amp.gain.value = 0.07
      rain.connect(band).connect(amp).connect(master); rain.start()
      thunderTimer = setTimeout(thunder, 6000); started = true
    } catch { /* no audio available: the game works the same without it */ }
  }
  watch(muted, (m) => { if (master) master.gain.value = m ? 0 : 0.5 })
  function stop() { clearTimeout(thunderTimer); void ctx?.close(); ctx = null; master = null; started = false }
  onMounted(() => { window.addEventListener('keydown', start, { once: true }); window.addEventListener('pointerdown', start, { once: true }) })
  onBeforeUnmount(() => { window.removeEventListener('keydown', start); window.removeEventListener('pointerdown', start); stop() })
  return { muted, toggle: () => { muted.value = !muted.value } }
}
