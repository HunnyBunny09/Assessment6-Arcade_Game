// The model manifest for Blackthorn Manor. Each entry names a GLB file that MAY exist in public/models.
// If the file is missing the scene draws the procedural stand-in instead (labelled as a placeholder in the docs).
// Visual only: nothing here says what is evidence or who did it. The game service decides that.
export type RoomKey = 'hall' | 'study' | 'library' | 'kitchen' | 'conservatory'

export interface ModelSpec {
  id: string
  room: RoomKey
  /** the file name inside public/models/<room>/ */
  file: string
  /** where it stands: x, y (up), z in the scene, in metres */
  at: [number, number, number]
  /** turn about the vertical axis, in radians */
  turn: number
  scale: number
  /** the FURNITURE entry in mansion.ts that blocks the player where this stands (if any) */
  collider?: string
}

export const MODEL_ROOT = '/models'
export const MODELS: ModelSpec[] = [
  { id: 'staircase', room: 'hall', file: 'staircase.glb', at: [0, 0, 3.6], turn: 0, scale: 1, collider: 'grand staircase' },
  { id: 'chandelier', room: 'hall', file: 'chandelier.glb', at: [0, 2.3, 0], turn: 0, scale: 1 },
  { id: 'grandfather-clock', room: 'hall', file: 'grandfather_clock.glb', at: [-1.2, 0, 1.8], turn: 0, scale: 1, collider: 'grandfather clock' },
  { id: 'console-north', room: 'hall', file: 'console_table.glb', at: [2.4, 0, -1.2], turn: 0, scale: 1, collider: 'hall console north' },
  { id: 'console-south', room: 'hall', file: 'console_table.glb', at: [-2.4, 0, 1.2], turn: Math.PI, scale: 1, collider: 'hall console south' },
  { id: 'portrait-1', room: 'hall', file: 'portrait_1.glb', at: [-2.4, 1.2, -1.36], turn: 0, scale: 1 },
  { id: 'portrait-2', room: 'hall', file: 'portrait_2.glb', at: [2.4, 1.2, -1.36], turn: 0, scale: 1 },
  { id: 'portrait-3', room: 'hall', file: 'portrait_3.glb', at: [2.4, 1.2, 1.36], turn: Math.PI, scale: 1 },
]

export const modelUrl = (spec: Pick<ModelSpec, 'room' | 'file'>) => `${MODEL_ROOT}/${spec.room}/${spec.file}`
export const modelsIn = (room: RoomKey) => MODELS.filter((m) => m.room === room)
export const modelById = (id: string) => MODELS.find((m) => m.id === id)
