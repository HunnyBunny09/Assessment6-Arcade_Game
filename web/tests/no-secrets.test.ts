import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join, relative } from 'node:path'

const ROOT = join(import.meta.dirname, '..')
const SKIP = new Set(['node_modules', '.nuxt', '.output', 'tests', '.data'])

function sources(folder: string): string[] {
  const found: string[] = []
  for (const name of readdirSync(folder)) {
    if (SKIP.has(name)) continue
    const path = join(folder, name)
    if (statSync(path).isDirectory()) found.push(...sources(path))
    else if (/\.(ts|vue|js|mjs|css|json)$/.test(name) && name !== 'package-lock.json') found.push(path)
  }
  return found
}

function scan(pattern: RegExp) {
  return sources(ROOT)
    .filter((file) => pattern.test(readFileSync(file, 'utf8')))
    .map((file) => relative(ROOT, file))
}

test('no secret name appears anywhere in the web app', () => {
  assert.deepEqual(scan(/INTERNAL_SECRET|LLM_API_KEY|JWT_SECRET|OPENAI_API_KEY|GOOGLE_API_KEY|sk-[A-Za-z0-9]{16}/), [])
})

test('the session is never kept in browser storage', () => {
  assert.deepEqual(scan(/localStorage|sessionStorage|indexedDB|document\.cookie/), [])
})

test('the browser never calls the gateway or a game directly', () => {
  const clientFiles = sources(join(ROOT, 'app')).map((file) => [file, readFileSync(file, 'utf8')] as const)
  const bad = clientFiles.filter(([, text]) => /:830[0-3]|127\.0\.0\.1|gatewayUrl/.test(text)).map(([file]) => relative(ROOT, file))
  assert.deepEqual(bad, [])
})

test('the only public setting is the password-reset switch', () => {
  const config = readFileSync(join(ROOT, 'nuxt.config.ts'), 'utf8').replace(/\/\/.*$/gm, '')
  const start = config.indexOf('public:')
  const block = config.slice(config.indexOf('{', start), config.indexOf('}', start) + 1)
  const names = [...block.matchAll(/(\w+)\s*:/g)].map((match) => match[1])
  assert.deepEqual(names, ['passwordReset'])
})
