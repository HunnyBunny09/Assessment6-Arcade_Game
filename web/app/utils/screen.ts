// Where a point in the 3D scene lands on the screen, so name tags and prompts can float above things.
export interface View { pos: [number, number, number]; look: [number, number, number]; fov: number; width: number; height: number }

export function toScreen(view: View, x: number, y: number, z: number): { x: number; y: number; visible: boolean } {
  const [px, py, pz] = view.pos
  let fx = view.look[0] - px
  let fy = view.look[1] - py
  let fz = view.look[2] - pz
  const fl = Math.hypot(fx, fy, fz) || 1
  fx /= fl; fy /= fl; fz /= fl
  // right = forward x up(0,1,0)
  let rx = -fz
  let rz = fx
  const rl = Math.hypot(rx, rz) || 1
  rx /= rl; rz /= rl
  // up = right x forward
  const ux = -rz * fy
  const uy = rz * fx - rx * fz
  const uz = rx * fy
  const vx = x - px
  const vy = y - py
  const vz = z - pz
  const depth = vx * fx + vy * fy + vz * fz
  if (depth <= 0.1) return { x: 0, y: 0, visible: false }
  const tan = Math.tan((view.fov * Math.PI) / 360)
  const aspect = view.width / Math.max(1, view.height)
  const ndcX = (vx * rx + vz * rz) / (depth * tan * aspect)
  const ndcY = (vx * ux + vy * uy + vz * uz) / (depth * tan)
  return {
    x: ((ndcX + 1) / 2) * view.width,
    y: ((1 - ndcY) / 2) * view.height,
    visible: Math.abs(ndcX) <= 1.2 && Math.abs(ndcY) <= 1.2,
  }
}
