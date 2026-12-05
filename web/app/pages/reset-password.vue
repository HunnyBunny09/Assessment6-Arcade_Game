<script setup lang="ts">
import { apiCall } from '~/composables/useApi'
import { describeProblem } from '~/utils/problems'
import { meetsRules, passwordRules } from '~/utils/passwords'
definePageMeta({ layout: 'auth' })
useHead({ title: 'Reset password · PlayHaven Arcade' })

const resetOn = useRuntimeConfig().public.passwordReset !== 'off'
const token = ref<string | null>(null) // kept in memory only
const manual = ref('')
const password = ref(''); const again = ref('')
const busy = ref(false); const error = ref(''); const done = ref(false)
const rules = computed(() => passwordRules(password.value))

onMounted(() => {
  token.value = readResetToken(window.location.hash)
  // Take the token out of the address bar and history.
  if (window.location.hash) history.replaceState(null, '', window.location.pathname)
})

async function submit() {
  error.value = ''
  const t = token.value ?? cleanResetToken(manual.value)
  if (!t) { error.value = 'That reset code does not look right. Copy it again from the email.'; return }
  if (!meetsRules(rules.value) || password.value !== again.value) {
    error.value = password.value !== again.value ? 'The two passwords are not the same.' : 'Please meet every password rule first.'
    return
  }
  busy.value = true
  const r = await apiCall('/api/auth/reset', 'POST', { token: t, password: password.value, password_again: again.value })
  busy.value = false
  password.value = ''; again.value = ''
  if (r.ok) { done.value = true; token.value = null } else error.value = describeProblem(r.problem)
}
</script>
<template>
  <div class="card auth-card">
    <p class="pixel" style="text-align:center;color:var(--accent-3);font-size:0.6rem">CONTINUE?</p>
    <h1 class="pixel" style="text-align:center;font-size:0.95rem">RESET PASSWORD</h1>
    <StatusBanner v-if="!resetOn" kind="info" text="Password reset is off in this build, because it has no email. Ask the person who runs the arcade." />
    <template v-else-if="done">
      <StatusBanner kind="success" text="Your password is changed. You can sign in now." />
      <NuxtLink class="btn" to="/login" style="width: 100%">Go to sign in</NuxtLink>
    </template>
    <form v-else novalidate @submit.prevent="submit">
      <StatusBanner v-if="error" kind="error" :text="error" />
      <div v-if="!token" class="field">
        <label for="code">Reset code</label>
        <input id="code" v-model="manual" autocomplete="off" spellcheck="false">
        <span class="hint">Open the link in your email, or paste the code from it here.</span>
      </div>
      <div class="field">
        <label for="np">New password</label>
        <input id="np" v-model="password" type="password" autocomplete="new-password" maxlength="256">
      </div>
      <PasswordRules :rules="rules" />
      <div class="field">
        <label for="np2">New password again</label>
        <input id="np2" v-model="again" type="password" autocomplete="new-password" maxlength="256">
      </div>
      <button class="btn pixel" style="width: 100%" :disabled="busy" type="submit">{{ busy ? 'LOADING…' : 'CHANGE PASSWORD' }}</button>
    </form>
    <p style="text-align: center; margin-top: 1rem"><NuxtLink to="/login">Back to sign in</NuxtLink></p>
  </div>
</template>
