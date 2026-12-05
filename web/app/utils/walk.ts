// Walking rules for any 3D arena: boxes you cannot enter, sliding along walls, and routes that go through doors.
export interface Point { x: number; z: number }
export interface Box { x1: number; z1: number; x2: number; z2: number }
export interface Layout { bounds: Box; solids: Box[] }

export const PLAYER_RADIUS = 0.28
const CELL = 0.5
const SPARE = 0.06

function touches(solids: Box[], x: number, z: number, r: number): boolean {
  for (const b of solids) {
    const cx = Math.max(b.x1, Math.min(x, b.x2))
    const cz = Math.max(b.z1, Math.min(z, b.z2))
    const dx = x - cx
    const dz = z - cz
    if (dx * dx + dz * dz < r * r) return true
  }
  return false
}

export function isFree(layout: Layout, x: number, z: number, r = PLAYER_RADIUS): boolean {
  const b = layout.bounds
  if (x < b.x1 + r || x > b.x2 - r || z < b.z1 + r || z > b.z2 - r) return false
  return !touches(layout.solids, x, z, r)
}

/** Move by (dx, dz); if that is blocked, slide along whichever axis is open. */
export function slide(layout: Layout, from: Point, dx: number, dz: number, r = PLAYER_RADIUS): Point {
  if (isFree(layout, from.x + dx, from.z + dz, r)) return { x: from.x + dx, z: from.z + dz }
  if (isFree(layout, from.x + dx, from.z, r)) return { x: from.x + dx, z: from.z }
  if (isFree(layout, from.x, from.z + dz, r)) return { x: from.x, z: from.z + dz }
  return from
}

/** True when a straight line between two points crosses one of the given boxes (for line of sight). */
export function lineBlocked(boxes: Box[], a: Point, b: Point): boolean {
  const steps = Math.max(1, Math.ceil(Math.hypot(b.x - a.x, b.z - a.z) / 0.1))
  for (let i = 1; i < steps; i++) {
    const t = i / steps
    if (touches(boxes, a.x + (b.x - a.x) * t, a.z + (b.z - a.z) * t, 0.02)) return true
  }
  return false
}

interface Grid { cols: number; rows: number; ok: Uint8Array }
const grids = new WeakMap<Layout, Grid>()

function gridFor(layout: Layout): Grid {
  const cached = grids.get(layout)
  if (cached) return cached
  const { bounds: b } = layout
  const cols = Math.ceil((b.x2 - b.x1) / CELL)
  const rows = Math.ceil((b.z2 - b.z1) / CELL)
  const ok = new Uint8Array(cols * rows)
  for (let j = 0; j < rows; j++) {
    for (let i = 0; i < cols; i++) {
      ok[i + j * cols] = isFree(layout, b.x1 + (i + 0.5) * CELL, b.z1 + (j + 0.5) * CELL, PLAYER_RADIUS + SPARE) ? 1 : 0
    }
  }
  const grid = { cols, rows, ok }
  grids.set(layout, grid)
  return grid
}

function cellOf(layout: Layout, grid: Grid, p: Point): [number, number] {
  const i = Math.floor((p.x - layout.bounds.x1) / CELL)
  const j = Math.floor((p.z - layout.bounds.z1) / CELL)
  return [Math.max(0, Math.min(grid.cols - 1, i)), Math.max(0, Math.min(grid.rows - 1, j))]
}

function nearestOpen(grid: Grid, i: number, j: number): [number, number] | null {
  let best: [number, number] | null = null
  let bestDist = Infinity
  const reach = 8
  for (let dj = -reach; dj <= reach; dj++) {
    for (let di = -reach; di <= reach; di++) {
      const a = i + di
      const b = j + dj
      if (a < 0 || b < 0 || a >= grid.cols || b >= grid.rows || !grid.ok[a + b * grid.cols]) continue
      const d = di * di + dj * dj
      if (d < bestDist) { bestDist = d; best = [a, b] }
    }
  }
  return best
}

/** Waypoints from one spot to another, going round walls and through doors. null when there is no way. */
export function findPath(layout: Layout, from: Point, to: Point): Point[] | null {
  const grid = gridFor(layout)
  const start = nearestOpen(grid, ...cellOf(layout, grid, from))
  const goal = nearestOpen(grid, ...cellOf(layout, grid, to))
  if (!start || !goal) return null
  const { cols, rows, ok } = grid
  const center = (i: number, j: number): Point => ({ x: layout.bounds.x1 + (i + 0.5) * CELL, z: layout.bounds.z1 + (j + 0.5) * CELL })
  const last = isFree(layout, to.x, to.z) ? { x: to.x, z: to.z } : center(goal[0], goal[1])
  const s = start[0] + start[1] * cols
  const g = goal[0] + goal[1] * cols
  if (s === g) return [last]

  const prev = new Int32Array(cols * rows).fill(-1)
  const queue: number[] = [s]
  prev[s] = s
  for (let head = 0; head < queue.length && prev[g] === -1; head++) {
    const at = queue[head]!
    const ci = at % cols
    const cj = Math.floor(at / cols)
    for (let dj = -1; dj <= 1; dj++) {
      for (let di = -1; di <= 1; di++) {
        if (di === 0 && dj === 0) continue
        const ni = ci + di
        const nj = cj + dj
        if (ni < 0 || nj < 0 || ni >= cols || nj >= rows) continue
        const next = ni + nj * cols
        if (!ok[next] || prev[next] !== -1) continue
        if (di !== 0 && dj !== 0 && (!ok[ci + di + cj * cols] || !ok[ci + (cj + dj) * cols])) continue
        prev[next] = at
        queue.push(next)
      }
    }
  }
  if (prev[g] === -1) return null
  const cells: number[] = []
  for (let at = g; at !== s; at = prev[at]!) cells.push(at)
  cells.reverse()
  const path = cells.map((c) => center(c % cols, Math.floor(c / cols)))
  path[path.length - 1] = last
  return path
}
