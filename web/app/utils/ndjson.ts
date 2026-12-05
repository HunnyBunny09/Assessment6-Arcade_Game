// The ask and compare answers arrive as lines of JSON, one event per line: token, error or done.
export type StreamEvent =
  | { type: 'token'; text: string }
  | { type: 'error'; code: string; message: string }
  | { type: 'done'; game: unknown }

const MAX_PARTIAL_LINE = 1_000_000

export function parseLine(line: string): StreamEvent | null {
  const text = line.trim()
  if (!text) return null
  let value: unknown
  try { value = JSON.parse(text) } catch { return null }
  if (typeof value !== 'object' || value === null) return null
  const item = value as Record<string, unknown>
  if (item.type === 'token' && typeof item.text === 'string') return { type: 'token', text: item.text }
  if (item.type === 'error' && typeof item.message === 'string') {
    return { type: 'error', code: typeof item.code === 'string' ? item.code : 'error', message: item.message.slice(0, 300) }
  }
  if (item.type === 'done' && typeof item.game === 'object' && item.game !== null) return { type: 'done', game: item.game }
  return null
}

export function createNdjsonParser() {
  let rest = ''
  return {
    push(chunk: string): StreamEvent[] {
      rest += chunk
      const lines = rest.split('\n')
      rest = lines.pop() ?? ''
      if (rest.length > MAX_PARTIAL_LINE) rest = ''
      return lines.map(parseLine).filter((event): event is StreamEvent => event !== null)
    },
    flush(): StreamEvent[] {
      const last = parseLine(rest)
      rest = ''
      return last ? [last] : []
    },
  }
}
