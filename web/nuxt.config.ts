// PlayHaven Arcade web app (Nuxt 4). The browser talks only to this app's /api routes; those forward to the gateway.
import { existsSync } from 'node:fs'

// The pixel heading font is a self-hosted npm package (no outside request, so the CSP is unchanged).
// If it is not installed yet, the arcade still builds and falls back to a monospace font.
const pixelFont = existsSync('node_modules/@fontsource/press-start-2p/index.css') ? ['@fontsource/press-start-2p'] : []

export default defineNuxtConfig({
  compatibilityDate: '2025-07-15',
  // A single-page app: the pages need the player's session cookie and a browser (3D), so nothing is rendered on
  // the server. The Nitro server still runs, and serves /api.
  ssr: false,
  // TresJS draws the 3D scenes. They are decoration only; every game decision is made by the game service.
  modules: ['@tresjs/nuxt'],
  devtools: { enabled: false },
  css: [...pixelFont, '~/assets/css/arcade.css', '~/assets/css/kitchen-show.css', '~/assets/css/quiz-show.css'],
  pageTransition: { name: 'page', mode: 'out-in' },
  devServer: { host: '127.0.0.1', port: 3100 },
  typescript: { strict: true },
  runtimeConfig: {
    // Server only. NUXT_GATEWAY_URL overrides it. There is no key, token or internal secret in this app.
    gatewayUrl: 'http://127.0.0.1:8300',
    public: {
      // 'off' for a build without email (Player build): the reset pages then say password reset is off.
      // NUXT_PUBLIC_PASSWORD_RESET overrides it.
      passwordReset: 'on',
      // 'on' in the Player build (the launcher sets it): errors on the sign-in page also open a dialog box.
      // NUXT_PUBLIC_ERROR_DIALOG overrides it.
      errorDialog: 'off',
    },
  },
  app: {
    head: {
      title: 'PlayHaven Arcade',
      htmlAttrs: { lang: 'en' },
      meta: [
        { name: 'viewport', content: 'width=device-width, initial-scale=1' },
        { name: 'description', content: 'Three AI mini games in one retro arcade.' },
        { name: 'referrer', content: 'no-referrer' },
      ],
    },
  },
})
