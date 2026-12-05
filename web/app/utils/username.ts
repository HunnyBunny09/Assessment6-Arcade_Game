// The username rule the gateway enforces (gateway/config.py USERNAME_PATTERN). Reserved names are checked by the server.
export const USERNAME_PATTERN = /^[A-Za-z0-9_]{3,20}$/

export interface UsernameRule { id: 'length' | 'chars'; label: string; ok: boolean }

export function usernameRules(username: string): UsernameRule[] {
  return [
    { id: 'length', label: '3 to 20 characters', ok: username.length >= 3 && username.length <= 20 },
    { id: 'chars', label: 'Letters, numbers and _ only', ok: username.length > 0 && /^[A-Za-z0-9_]*$/.test(username) },
  ]
}

export const usernameOk = (username: string) => USERNAME_PATTERN.test(username)
