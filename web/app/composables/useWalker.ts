import { onBeforeUnmount, onMounted, ref, shallowRef, type Ref } from 'vue'
import { HANDLED_KEYS, isTypingTarget, readSteer } from '~/utils/keys'
import { findPath, slide, type Layout, type Point } from '~/utils/walk'

export interface WalkerOptions {
  layout: Layout
  spawn: Point
  still: Ref<boolean>
  /** called once per frame after the player and camera have moved */
  onFrame?: (dt: number, t: number) => void
  /** called when the player takes over with the keyboard */
  onManual?: () => void
  /** a point the camera should lean towards (for example the middle of the room you are in) */
  lookBias?: (p: Point) => Point | null
}

const SPEED = 3.4

/** Shared by every 3D arena: keyboard and click-to-walk movement with collision, and a camera that follows or frames. */
export function useWalker(o: WalkerOptions) {
  const player = ref<Point>({ ...o.spawn })
  const facing = ref(0)
  const moving = ref(false)
  const azimuth = ref(0)
  const t = ref(0)
  const camPos = ref<[number, number, number]>([o.spawn.x, 7, o.spawn.z + 8.5])
  const camLook = ref<[number, number, number]>([o.spawn.x, 0.6, o.spawn.z])
  const framed = shallowRef<Point | null>(null)

  let path: Point[] = []
  let raf = 0
  let last = 0
  let stuck = 0
  const down = new Set<string>()

  function walkTo(x: number, z: number): boolean {
    const route = findPath(o.layout, player.value, { x, z })
    framed.value = null
    path = route ?? []
    return route !== null
  }
  const frameOn = (point: Point | null) => { framed.value = point }
  const stopWalking = () => { path = [] }

  function onKeyDown(e: KeyboardEvent) {
    if (e.ctrlKey || e.metaKey || e.altKey || isTypingTarget(e.target as HTMLElement | null)) return
    const key = e.key.toLowerCase()
    if (!HANDLED_KEYS.has(key)) return
    if (key.startsWith('arrow')) e.preventDefault()
    down.add(key)
  }
  const onKeyUp = (e: KeyboardEvent) => { down.delete(e.key.toLowerCase()) }
  const onBlur = () => down.clear()

  function turnToward(current: number, target: number, k: number): number {
    const diff = ((((target - current + Math.PI) % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI)) - Math.PI
    return current + diff * k
  }

  function tick(ms: number) {
    const dt = Math.min(0.05, Math.max(0.001, (ms - last) / 1000 || 0.016))
    last = ms
    t.value = ms / 1000

    const steer = readSteer(down)
    if (steer.turn) azimuth.value += steer.turn * dt * 1.8

    let dx = 0
    let dz = 0
    if (steer.right || steer.forward) {
      if (path.length || framed.value) o.onManual?.()
      path = []
      framed.value = null
      const fx = -Math.sin(azimuth.value)
      const fz = -Math.cos(azimuth.value)
      const rx = Math.cos(azimuth.value)
      const rz = -Math.sin(azimuth.value)
      dx = rx * steer.right + fx * steer.forward
      dz = rz * steer.right + fz * steer.forward
      const len = Math.hypot(dx, dz) || 1
      dx /= len; dz /= len
    } else if (path.length) {
      const goal = path[0]!
      const gx = goal.x - player.value.x
      const gz = goal.z - player.value.z
      const dist = Math.hypot(gx, gz)
      if (dist < 0.12) path.shift()
      else { dx = gx / dist; dz = gz / dist }
    }

    if (dx || dz) {
      const step = Math.min(SPEED * dt, 0.2)
      const next = slide(o.layout, player.value, dx * step, dz * step)
      const moved = Math.hypot(next.x - player.value.x, next.z - player.value.z)
      if (moved > 0.0005) { player.value = next; stuck = 0 } else if (path.length && (stuck += dt) > 0.4) { path = []; stuck = 0 }
      facing.value = turnToward(facing.value, Math.atan2(dx, dz), 1 - Math.exp(-dt * 14))
      moving.value = moved > 0.0005
    } else {
      moving.value = false
    }

    // camera: follow the player, or frame a target up close
    const f = framed.value
    const lean = f ? null : (o.lookBias?.(player.value) ?? null)
    const look: [number, number, number] = f
      ? [f.x, 0.9, f.z]
      : lean
        ? [player.value.x * 0.65 + lean.x * 0.35, 0.6, player.value.z * 0.65 + lean.z * 0.35]
        : [player.value.x, 0.6, player.value.z]
    const dist = f ? 6.2 : lean ? 9.4 : 11
    const height = f ? 4.4 : lean ? 7.4 : 8.6
    const want: [number, number, number] = [look[0] + Math.sin(azimuth.value) * dist, look[1] + height, look[2] + Math.cos(azimuth.value) * dist]
    const k = 1 - Math.exp(-dt * (o.still.value ? 18 : 3.5))
    camPos.value = [camPos.value[0] + (want[0] - camPos.value[0]) * k, camPos.value[1] + (want[1] - camPos.value[1]) * k, camPos.value[2] + (want[2] - camPos.value[2]) * k]
    camLook.value = [camLook.value[0] + (look[0] - camLook.value[0]) * k, camLook.value[1] + (look[1] - camLook.value[1]) * k, camLook.value[2] + (look[2] - camLook.value[2]) * k]

    o.onFrame?.(dt, t.value)
    raf = requestAnimationFrame(tick)
  }

  onMounted(() => {
    window.addEventListener('keydown', onKeyDown)
    window.addEventListener('keyup', onKeyUp)
    window.addEventListener('blur', onBlur)
    raf = requestAnimationFrame(tick)
  })
  onBeforeUnmount(() => {
    cancelAnimationFrame(raf)
    window.removeEventListener('keydown', onKeyDown)
    window.removeEventListener('keyup', onKeyUp)
    window.removeEventListener('blur', onBlur)
  })

  return { player, facing, moving, azimuth, t, camPos, camLook, framed, walkTo, frameOn, stopWalking }
}
