export default defineEventHandler((event) => relay(event, { method: 'GET', path: '/me' }))
