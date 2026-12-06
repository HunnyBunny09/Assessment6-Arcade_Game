<script setup lang="ts">
import { apiCall } from '~/composables/useApi'
import { describeProblem } from '~/utils/problems'
import { matchRule, meetsRules, passwordRules } from '~/utils/passwords'
import { usernameOk, usernameRules } from '~/utils/username'
import { retryText } from '~/utils/problems'
import ErrorDialog from '~/components/ui/ErrorDialog.vue'
definePageMeta({ layout: 'auth' })
useHead({ title: 'Insert coin · PlayHaven Arcade' })

const route = useRoute()
const config = useRuntimeConfig()
const resetOn = config.public.passwordReset !== 'off'
const dialogOn = config.public.errorDialog === 'on'
const { login, register } = useSession()

type Mode = 'signin' | 'register' | 'forgot'
const mode = ref<Mode>('signin')
const email = ref(''); const username = ref(''); const password = ref(''); const again = ref('')
const busy = ref(false)
const error = ref(''); const notice = ref('')
const rules = computed(() => [...passwordRules(password.value, email.value, username.value), matchRule(password.value, again.value)])
const userRules = computed(() => usernameRules(username.value))

// Live Retry-After countdown after a 429. The server decides the number; this only counts it down.
const wait = ref(0)
let timer: ReturnType<typeof setInterval> | undefined
function startWait(seconds: number) {
  wait.value = Math.ceil(seconds)
  clearInterval(timer)
  timer = setInterval(() => {
    wait.value -= 1
    if (wait.value <= 0) { wait.value = 0; clearInterval(timer) }
  }, 1000)
}
onBeforeUnmount(() => clearInterval(timer))
const waitText = computed(() => (wait.value > 0 ? `Too many tries. ${retryText(wait.value)}` : ''))

function pick(m: Mode) { mode.value = m; error.value = ''; notice.value = ''; password.value = ''; again.value = '' }

async function submit() {
  error.value = ''; notice.value = ''
  if (wait.value > 0) return
  if (mode.value === 'register' && !usernameOk(username.value)) { error.value = 'Pick a username that meets the rules.'; return }
  if (mode.value === 'register' && (!meetsRules(passwordRules(password.value, email.value, username.value)) || password.value !== again.value)) {
    error.value = password.value !== again.value ? 'The two passwords are not the same.' : 'Please meet every password rule first.'
    return
  }
  busy.value = true
  try {
    if (mode.value === 'forgot') {
      const r = await apiCall('/api/auth/forgot', 'POST', { email: email.value })
      if (r.ok) notice.value = 'If that email has an account, a link is on its way.'
      else if (r.problem.status === 429 && r.problem.retryAfter) startWait(r.problem.retryAfter)
      else error.value = describeProblem(r.problem)
      return
    }
    const problem = mode.value === 'signin'
      ? await login(email.value, password.value)
      : await register(email.value, username.value, password.value, again.value)
    if (problem) {
      if (problem.status === 429 && problem.retryAfter) startWait(problem.retryAfter)
      else error.value = describeProblem(problem)
      return
    }
    password.value = ''; again.value = ''
    await navigateTo(safeNext(route.query.next))
  } catch (e) {
    console.error('sign-in page error', e)
    error.value = 'Something went wrong on this page. Please reload and try again.'
  } finally { busy.value = false }
}
</script>
<template>
  <div class="card auth-card cabinet">
    <p class="coin-line pixel" aria-hidden="true">INSERT COIN</p>
    <h1 class="title pixel">PLAYHAVEN <span>ARCADE</span></h1>
    <p class="tagline">Three games. Three AI frameworks. One arcade.</p>
    <p class="select pixel">{{ mode === 'forgot' ? 'LOST YOUR CODE?' : 'PLAYER SELECT' }}</p>

    <div v-if="mode !== 'forgot'" class="tabs" role="tablist">
      <button role="tab" :aria-selected="mode === 'signin'" @click="pick('signin')">SIGN IN</button>
      <button role="tab" :aria-selected="mode === 'register'" @click="pick('register')">CREATE ACCOUNT</button>
    </div>
    <h2 v-else class="sub">Forgot your password?</h2>

    <StatusBanner v-if="error && !dialogOn" kind="error" :text="error" />
    <ErrorDialog v-if="error && dialogOn" title="Could not sign in" :text="error" @close="error = ''" />
    <StatusBanner v-if="waitText" kind="error" :text="waitText" />
    <StatusBanner v-if="notice" kind="success" :text="notice" />
    <StatusBanner v-if="mode === 'forgot' && !resetOn" kind="info" text="Password reset is off in this build, because it has no email. Ask the person who runs the arcade." />

    <form v-if="mode !== 'forgot' || resetOn" novalidate @submit.prevent="submit">
      <div class="field">
        <label for="email">Email</label>
        <input id="email" v-model="email" type="email" autocomplete="email" required maxlength="320">
      </div>
      <template v-if="mode === 'register'">
        <div class="field">
          <label for="username">Username</label>
          <input id="username" v-model="username" autocomplete="username" required maxlength="20">
        </div>
        <RuleList title="USERNAME RULES" :items="userRules" />
      </template>
      <template v-if="mode !== 'forgot'">
        <div class="field">
          <label for="password">Password</label>
          <input id="password" v-model="password" type="password" required maxlength="256"
            :autocomplete="mode === 'signin' ? 'current-password' : 'new-password'">
        </div>
        <template v-if="mode === 'register'">
          <PasswordRules :rules="rules" />
          <div class="field">
            <label for="again">Confirm password</label>
            <input id="again" v-model="again" type="password" required maxlength="256" autocomplete="new-password">
          </div>
        </template>
      </template>
      <button class="btn pixel" style="width: 100%" :disabled="busy || wait > 0" type="submit">
        {{ wait > 0 ? `WAIT ${wait}s` : busy ? 'LOADING…' : mode === 'signin' ? 'PRESS START' : mode === 'register' ? 'CREATE PLAYER' : 'SEND RESET LINK' }}
      </button>
    </form>

    <p style="text-align: center; margin: 1rem 0 0">
      <button v-if="mode === 'signin'" class="btn link" @click="pick('forgot')">Forgot password?</button>
      <button v-if="mode === 'forgot'" class="btn link" @click="pick('signin')">Back to sign in</button>
    </p>
  </div>
</template>
<style scoped>
.cabinet { clip-path: none; border-color: var(--accent); box-shadow: 0 0 0 3px #000, 0 0 28px color-mix(in srgb, var(--accent) 55%, transparent), 6px 6px 0 #000; position: relative; }
.cabinet::before, .cabinet::after { content: ''; position: absolute; width: 14px; height: 14px; background: var(--accent-3); }
.cabinet::before { top: -7px; left: -7px; box-shadow: calc(100% + 0px) 0 0 transparent; }
.cabinet::after { bottom: -7px; right: -7px; background: var(--accent-2); }
.coin-line { text-align: center; color: var(--accent-3); font-size: 0.6rem; animation: blink 1.2s steps(2) infinite; margin: 0 0 0.6rem; }
.title { text-align: center; font-size: 1.05rem; text-shadow: 3px 3px 0 #000; margin-bottom: 0.4rem; }
.title span { color: var(--accent); }
.tagline { color: var(--muted); text-align: center; margin: 0 0 1rem; }
.select { text-align: center; color: var(--accent-2); font-size: 0.6rem; margin: 0 0 0.6rem; }
.sub { text-align: center; font-size: 1.1rem; }
</style>
