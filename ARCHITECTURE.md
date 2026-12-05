# Architecture

```
Browser ──HTTPS/HTTP──> Nuxt 4 app (port 3100)
                         │  pages + /api routes (cookies stay HttpOnly)
                         ▼
                      Gateway (FastAPI, 127.0.0.1:8300)
                         │  JWT, rate limits, allow-list, internal secret
          ┌──────────────┼──────────────┐
          ▼              ▼              ▼
   Midnight Mansion  Fridge Wars   Quiz Showdown
   127.0.0.1:8301   127.0.0.1:8302  127.0.0.1:8303
   LangChain+LangGraph  CrewAI      Google ADK
          │              │              │
          └──── model provider (or the free practice model) ────┘

Gateway data: PostgreSQL (accounts, results) and Redis (rate-limit counters).
Test mailbox (Mailpit) receives "Forgot password" mail in development.
```

## One rule everywhere

The model writes content. **Python decides.** Scores, timers, limits, who is guilty, whether an answer is right and
whether a dish is accepted are computed in code from the game's own data. The model never sees a secret (the killer, the
quiz answer key), and the browser never sends a score.

## Components

**Nuxt 4 app (`web/`).** A single-page app. The browser calls only `/api/...` routes on the Nuxt server
(`web/server/api`). Those routes check the method and path against an allow-list (`utils/paths.ts`), limit body size,
add the player's cookies and forward to the gateway. Sign-in cookies are HttpOnly and set by the server; the page keeps no
token in browser storage. A middleware adds security headers and a strict Content Security Policy.

**Gateway (`gateway/`).**
- `accounts.py`, `security.py`: sign-up, sign-in, refresh, logout, password reset, hashed passwords (Argon2), JWT
  access and refresh tokens.
- `limits.py`: server-side rate limits in Redis (login, register, forgot, new game, actions, leaderboard) and a daily
  model-action budget per player. A limit answers 429 with `Retry-After`.
- `proxy.py`: forwards only allow-listed game routes and adds the internal secret and the player id.
- `results.py`: when a game's own reply says it has finished, the gateway records the result from that reply and serves the leaderboard. No score comes from the browser.
- `mailer.py`: password-reset mail (SMTP). `db.py`: PostgreSQL tables, created at start-up.

**Games.** Each is its own FastAPI service that accepts calls only from the gateway (`x-internal-secret`).
- *Midnight Mansion*: a LangGraph graph with a confirmation pause (`interrupt`) before every accusation; LangChain
  prompts per suspect; the solution lives only in `data/solution.json`, opened only by `case.judge`.
- *Fridge Wars*: CrewAI agents and tasks run inside a CrewAI Flow (`CookingFlow`); Python rules decide the dish score and whether an order is served or refused.
- *Quiz Showdown*: Google ADK agents write questions and play three contestants; the engine keeps the timer, rounds and
  scoring.

**Shared code.** `shared/` (settings, structured JSON logs with a request id per click, call recorder, optional trace) and
`harness/guard.py` (input cleaning, output validation, step and token budgets, leak check). Details per game are in
`HARNESS.md`.

## Quality and cost

`evals/` runs fixed cases per game (normal, edge, attack) and exits with code 0 only when each kind meets its
threshold. `report.py` plays 20 games per title and writes the cost and latency report in `reports/`.

## Two deployments

| | Developer / Docker | Player build |
|---|---|---|
| Database | PostgreSQL | not built yet |
| Rate-limit counters | Redis | not built yet |
| Start | `docker compose up --build` or `start_dev.cmd` | not built yet |

`docker-compose.yml` runs the gateway and the three games in one container (each on 127.0.0.1) and the Nuxt app in a
second container that shares its network, so nothing but port 3100 is published.
