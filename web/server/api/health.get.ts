import { GatewayDown, callGateway } from '../utils/gateway-client.ts'

// 200 only when the gateway answers and all three games are running; 503 otherwise (for Docker health checks).
export default defineEventHandler(async (event) => {
  const config = useRuntimeConfig(event)
  try {
    const reply = await callGateway({ baseUrl: String(config.gatewayUrl), method: 'GET', path: '/health/games' })
    const games = (reply.json ?? {}) as Record<string, string>
    const running = reply.status === 200 && Object.values(games).every((state) => state === 'running')
    setResponseStatus(event, running ? 200 : 503)
    return { status: running ? 'ok' : 'degraded', web: 'running', gateway: 'running', games }
  } catch (error) {
    if (!(error instanceof GatewayDown)) throw error
    setResponseStatus(event, 503)
    return { status: 'degraded', web: 'running', gateway: 'not running', games: {} }
  }
})
