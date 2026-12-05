// Procedural textures drawn on a 2D canvas (browser only). They give the placeholder rooms real surface detail
// (wood grain, wallpaper, rain) without any image files. A real GLB with its own textures replaces them.
// @ts-ignore three ships without type declarations here (@types/three is not installed)
import { CanvasTexture, RepeatWrapping, SRGBColorSpace } from 'three'

// eslint-disable-next-line @typescript-eslint/no-explicit-any
export type Texture = any

function canvas(w: number, h: number): [HTMLCanvasElement, CanvasRenderingContext2D] {
  const c = document.createElement('canvas'); c.width = w; c.height = h
  return [c, c.getContext('2d')!]
}
function finish(c: HTMLCanvasElement, repeatX = 1, repeatY = 1): Texture {
  const t = new CanvasTexture(c)
  t.wrapS = t.wrapT = RepeatWrapping; t.repeat.set(repeatX, repeatY); t.colorSpace = SRGBColorSpace; t.anisotropy = 4
  return t
}
// a repeatable noise so the grain is the same every visit
function rng(seed: number) { let s = seed; return () => { s = (s * 16807) % 2147483647; return s / 2147483647 } }

/** Dark polished floorboards. `w` and `d` are the floor size in metres, so the planks stay a believable size. */
export function planks(w: number, d: number): Texture {
  const [c, g] = canvas(256, 256); const r = rng(7)
  const rows = 8, rowH = 256 / rows
  for (let i = 0; i < rows; i++) {
    const shade = 52 + Math.floor(r() * 26)
    g.fillStyle = `rgb(${shade + 20}, ${shade}, ${shade - 16})`; g.fillRect(0, i * rowH, 256, rowH)
    for (let k = 0; k < 14; k++) { g.strokeStyle = `rgba(20,10,5,${0.08 + r() * 0.14})`; g.beginPath(); const y = i * rowH + r() * rowH; g.moveTo(0, y); g.bezierCurveTo(80, y + r() * 3 - 1.5, 170, y + r() * 3 - 1.5, 256, y); g.stroke() }
    g.fillStyle = 'rgba(0,0,0,0.55)'; g.fillRect(0, i * rowH, 256, 1.5)
    const joint = r() * 256; g.fillRect(joint, i * rowH, 1.5, rowH)
  }
  return finish(c, Math.max(1, w / 2), Math.max(1, d / 2))
}

/** Faded Victorian wallpaper with a stripe and a small damask motif. */
export function wallpaper(): Texture {
  const [c, g] = canvas(128, 128)
  g.fillStyle = '#5b3a46'; g.fillRect(0, 0, 128, 128)
  g.fillStyle = 'rgba(255,230,200,0.08)'; for (let x = 0; x < 128; x += 32) g.fillRect(x, 0, 14, 128)
  g.fillStyle = 'rgba(214,170,110,0.35)'
  for (const [x, y] of [[16, 32], [80, 96]] as const) { g.beginPath(); g.ellipse(x, y, 7, 11, 0, 0, Math.PI * 2); g.fill(); g.beginPath(); g.ellipse(x, y - 14, 4, 6, 0, 0, Math.PI * 2); g.fill() }
  return finish(c, 3, 1)
}

/** A rain-streaked window pane. Scroll `offset.y` to make the drops run. */
export function rain(): Texture {
  const [c, g] = canvas(128, 256); const r = rng(11)
  const grad = g.createLinearGradient(0, 0, 0, 256); grad.addColorStop(0, '#1d2744'); grad.addColorStop(1, '#2f3d63')
  g.fillStyle = grad; g.fillRect(0, 0, 128, 256)
  for (let i = 0; i < 70; i++) { const x = r() * 128, y = r() * 256, len = 14 + r() * 40; g.strokeStyle = `rgba(190,215,255,${0.18 + r() * 0.4})`; g.lineWidth = 1 + r() * 1.2; g.beginPath(); g.moveTo(x, y); g.lineTo(x - 2, y + len); g.stroke() }
  for (let i = 0; i < 40; i++) { g.fillStyle = `rgba(210,230,255,${0.2 + r() * 0.3})`; g.beginPath(); g.arc(r() * 128, r() * 256, 1 + r() * 2.4, 0, Math.PI * 2); g.fill() }
  return finish(c)
}

const SKIN = ['#d9b79a', '#c9a587', '#e2c3a8']
/** A dim oil-portrait stand-in: a head and shoulders in period dress against a dark ground. Decorative only. */
export function portrait(variant: number): Texture {
  const [c, g] = canvas(128, 160)
  const bg = g.createRadialGradient(64, 60, 10, 64, 80, 110); bg.addColorStop(0, '#4a3a2a'); bg.addColorStop(1, '#14100c'); g.fillStyle = bg; g.fillRect(0, 0, 128, 160)
  g.fillStyle = ['#2a1e2e', '#1f2a24', '#3a2020'][variant % 3]!; g.beginPath(); g.ellipse(64, 150, 54, 46, 0, Math.PI, 0); g.fill()
  g.fillStyle = SKIN[variant % 3]!; g.beginPath(); g.ellipse(64, 66, 22, 28, 0, 0, Math.PI * 2); g.fill()
  g.fillStyle = ['#2a1a10', '#bfbfc4', '#5a3a1a'][variant % 3]!; g.beginPath(); g.ellipse(64, 48, 25, 16, 0, Math.PI, 0); g.fill()
  g.fillStyle = '#e8e0d0'; g.fillRect(52, 92, 24, 8)
  g.fillStyle = 'rgba(0,0,0,0.35)'; g.fillRect(0, 0, 128, 160);
  return finish(c)
}
