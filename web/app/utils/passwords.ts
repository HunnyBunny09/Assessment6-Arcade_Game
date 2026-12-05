// The same password rules the gateway enforces (gateway/config.py). The server always has the last word;
// these ticks only help the player while typing. "Not a very common password" is checked by the server on submit.
export const MIN_PASSWORD = 10
export const MAX_PASSWORD = 256

export interface PasswordRule {
  id: 'length' | 'different'
  label: string
  ok: boolean
}

export function passwordRules(password: string, email = '', username = ''): PasswordRule[] {
  const lowered = password.toLowerCase()
  const same = lowered === email.trim().toLowerCase() || lowered === username.trim().toLowerCase()
  return [
    {
      id: 'length',
      label: `${MIN_PASSWORD} to ${MAX_PASSWORD} characters`,
      ok: password.length >= MIN_PASSWORD && password.length <= MAX_PASSWORD,
    },
    {
      id: 'different',
      label: 'Not the same as your email or username',
      ok: password.length > 0 && !same,
    },
  ]
}

export function meetsRules(rules: PasswordRule[]): boolean {
  return rules.every((rule) => rule.ok)
}

export interface MatchRule { id: 'match'; label: string; ok: boolean }

/** The "type it again" check, shown with the other ticks. */
export function matchRule(password: string, again: string): MatchRule {
  return { id: 'match', label: 'Both passwords match', ok: again.length > 0 && password === again }
}
