# Security

Status: sections 1 to 6 are written from the code and from checks run on 2026-12-06. **Section 7 (the HTTP versus HTTPS
capture) still has to be completed with screenshots.**

## 1. Who can reach what

| Piece | Reachable from | Protected by |
|---|---|---|
| Nuxt app (port 3100) | The browser | Allow-listed `/api` routes, security headers, HttpOnly cookies |
| Gateway (127.0.0.1:8300) | The Nuxt server only | JWT, rate limits, allow-listed game routes |
| Games (127.0.0.1:8301 to 8303) | The gateway only | `x-internal-secret` header, checked with a constant-time compare |
| PostgreSQL, Redis, Mailpit (Docker) | Inside the compose network | Not published to the host (Mailpit's web page is on `127.0.0.1:8025` only) |

In `docker-compose.yml` the gateway and games listen on `127.0.0.1` inside one container, and the Nuxt container shares
that container's network. Only port 3100 is published. There are no privileged containers, no host networking and no
Docker socket.

## 2. Cookies and tokens

- The gateway sets two cookies, both `HttpOnly` and `Secure`: the access cookie (`SameSite=Lax`, path `/`) and the
  refresh cookie (`SameSite=Strict`, restricted to the refresh path). The Nuxt server rewrites them for the browser and
  adds `HttpOnly` if it is missing.
- No token is kept in browser storage. A web test (`web/tests/no-secrets.test.ts`) fails if front-end code uses
  `localStorage`, `sessionStorage`, `indexedDB` or `document.cookie`.
- Access tokens last 15 minutes and refresh tokens 7 days. Passwords are hashed with Argon2.
- Nothing secret is in an address: passwords, tokens and emails travel in the request body. A reset token is read from
  the URL fragment (after `#`), which browsers do not send to servers.

## 3. Responses and headers

- The Nuxt server adds `X-Content-Type-Options`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`,
  `Permissions-Policy`, `Cross-Origin-Opener-Policy` and a Content Security Policy that allows only this site
  (`default-src 'self'`, `frame-ancestors 'none'`, `object-src 'none'`).
- `Strict-Transport-Security` (HSTS, one year) is sent on secure connections, by both the Nuxt server and the gateway.
- `Cache-Control: no-store` is set on responses by the Nuxt server and the gateway.
- The browser can only ask for allow-listed routes (`web/server/utils/paths.ts`, mirrored in `gateway/proxy.py`). There
  is no route that accepts a score. Request bodies are limited to 16 KB.
- Responses never include the password hash, token hashes, the internal secret, the model key, the killer, the quiz
  answer key or error stack traces. This is covered by the gateway and game tests and by the evaluation attack cases.

## 4. Rate limits

Enforced on the server in Redis, per player or address. A refused request returns 429 with `Retry-After`.

| Action | Limit |
|---|---|
| Sign in | 5 per 15 minutes |
| Register | 5 per hour |
| Forgot password | 3 per hour |
| Game actions | 30 per minute |
| Start a new game | 10 per hour |
| Leaderboard | 60 per minute |
| Model actions per player | 300 per day |

## 5. Secrets in the repository

- `.env` is in `.gitignore` and was never committed. `.env.example` lists names only.
- On 2026-12-05 the whole git history was searched for key patterns (`sk-`, `AIza`, `JWT_SECRET=`, `LLM_API_KEY=`). The
  only matches were obviously fake test strings and empty names in `.env.example`.
- In Docker, `JWT_SECRET` and `INTERNAL_SECRET` are generated at start-up unless set in `.env`, so no secret is baked
  into an image.
- Logs mask secret values and test checks confirm a planted fake key never appears in a log.

## 6. Dependency audit (2026-12-06)

| Tool | Result | What I did |
|---|---|---|
| `pip-audit` on gateway, Midnight Mansion, Fridge Wars, Quiz Showdown requirements | No known vulnerabilities in any of the four | Nothing needed |
| `npm audit` on the web app, first run | 10 findings, 1 high, all in `tar` (a build-time dependency of Nuxt's file tracer) | `npm audit fix` could not fix it: the patched `tar` is 8.x but the package that uses it asks for 7.x. I added an npm `overrides` entry in `web/package.json` forcing `tar` 8.x. Tests (156 pass) and `npm run build` still succeed |
| `npm audit` on the web app, after the override | 9 moderate findings left, all in one nested copy of `minimatch` used by `readdir-glob`, from `archiver`, from Nitro (Nuxt's server builder). Advisories: GHSA-g3hv-75wg-m249 (denial of service in glob handling) and GHSA-c859-jr93-m5j4 (`minimatch.escape()` output) | **Accepted, not fixed.** The only offered fix, `npm audit fix --force`, installs `nuxt@4.6.3`, a breaking change. The code runs only while building the app, on patterns the developer controls. It is not part of what players run and no player input reaches it. To be re-checked before any real deployment |

Advisory pages read for the tools this project relies on: Caddy (security advisories page, referenced in the brief),
Nuxt, FastAPI and the model libraries are covered by the audits above. Caddy is pinned to **2.11.9 or newer** because the
2.11.8 release fixed the most recent advisories; this project uses only `reverse_proxy` and no `file_server`, `rewrite`
or `php_fastcgi`.

## 7. HTTPS and private traffic (TO COMPLETE)

Day-to-day development uses `http://localhost`, which never leaves the computer. For the transport test and the demo the
page is served over HTTPS by Caddy using the `Caddyfile` in this repository:

```
arcade.localhost {
    reverse_proxy 127.0.0.1:3100
}
```

Caddy redirects plain HTTP to HTTPS by default and gets a local certificate. Run it with `caddy run`.

To fill in after capturing with Wireshark:

| Check | Evidence |
|---|---|
| Caddy version used | _fill in the output of `caddy version` (must be 2.11.9 or newer)_ |
| Sign-in over plain HTTP: password readable | _screenshot_ |
| Sign-in over HTTPS: password not readable | _screenshot_ |
| HTTP redirects to HTTPS | _output of the redirect check_ |
| HSTS header present over HTTPS | _output of the header check_ |
