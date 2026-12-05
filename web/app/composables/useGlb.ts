// @ts-ignore three ships without type declarations here (@types/three is not installed); the file is plain JavaScript
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'

/* eslint-disable @typescript-eslint/no-explicit-any */
export type Object3D = any
type Texture = any
type Material = any
type Mesh = any

// Loads a GLB from our own origin (the page's security policy allows nothing else). A missing file is NOT an error:
// the caller gets null and draws its procedural stand-in. Each file is fetched once and shared.
const cache = new Map<string, Promise<Object3D | null>>()
let loader: GLTFLoader | null = null

async function fetchModel(url: string): Promise<Object3D | null> {
  try {
    const response = await fetch(url, { credentials: 'same-origin' })
    const type = response.headers.get('content-type') ?? ''
    // a dev server may answer a missing file with the app's HTML page: that is "missing", not a model
    if (!response.ok || type.includes('text/html')) return null
    loader ??= new GLTFLoader()
    const gltf = await loader.parseAsync(await response.arrayBuffer(), '')
    return gltf.scene
  } catch {
    return null
  }
}

/** A private copy of the model (so a file used twice can stand in two places), or null when there is no such file. */
export async function loadGlb(url: string): Promise<Object3D | null> {
  if (!cache.has(url)) cache.set(url, fetchModel(url))
  const found = await cache.get(url)!
  return found ? found.clone(true) : null
}

/** Free the GPU memory of everything loaded. Call when leaving the mansion. */
export async function disposeGlbs(): Promise<void> {
  for (const pending of cache.values()) {
    const scene = await pending
    scene?.traverse((node: Object3D) => {
      const mesh = node as Mesh
      mesh.geometry?.dispose?.()
      const materials = (Array.isArray(mesh.material) ? mesh.material : [mesh.material]).filter(Boolean) as Material[]
      for (const material of materials) {
        for (const value of Object.values(material)) if ((value as Texture | null)?.isTexture) (value as Texture).dispose()
        material.dispose()
      }
    })
  }
  cache.clear()
}
