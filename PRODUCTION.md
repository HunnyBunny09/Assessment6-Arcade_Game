# Running the AI Arcade in production

What we would add before real players arrive: how we evaluate, what we watch, what raises an alert, what we log
and what we never log.

## 1. Evaluation in production

| Item | What we do | Why |
|---|---|---|
| Evals in CI on every change | `python evals/run.py --model fake` runs on every pull request; the build fails on a non-zero exit code | A prompt or code change cannot silently break a rule |
| Safety cases block releases | Attack cases must pass at 100% per game; one `SAFETY FAIL` stops the release even if every normal case passes | A leaked secret or a bypassed allergy check is never shipped |
| Re-run when the model changes | `python evals/run.py --model real` and `python report.py --runs 20` after any model or prompt change, compared with the last run in `evals/results/history.jsonl` and the previous `reports/summary.json` | Providers update models and behaviour can shift |
| Sample live games | Each week, review a small random sample of traces in Phoenix; every bad game becomes a new case in `evals/cases/<game>.json` | The case set keeps growing with real failures |
| Player feedback (optional) | A thumbs up or down per game, stored with the game's request ID | Links a complaint to its trace |

## 2. Latency and cost

| Item | What we do | Why |
|---|---|---|
| Record every model call | `shared/recorder.py` records game, step, start and end time, input and output tokens, model, outcome and retries, and writes a `model_call` log line with latency and cost | The same fields as the cost report, now for live traffic |
| Dashboard | From the `model_call` log lines: p50 and p95 latency, cost per game, and error rate, per game and per model; plus the count of log lines per level | Shows trends, not one average |
| Budgets | Per game (12 questions and 20,000 tokens in Mystery, 3 attempts in Kitchen, 5 rounds in Quiz), per player per day (300 model actions in the gateway), and a monthly spending cap at the provider | A stuck loop or an attacker cannot run up the bill |
| Timeouts and capped retries | 30-second model timeout (60 for a kitchen step), at most one retry, 60-second gateway timeout | A slow model cannot hang the page |
| Re-run the 20-game report | After every model or prompt change | Keeps the cost estimate honest |

### Alerts

| Alert | Fires when | First thing to check |
|---|---|---|
| Slow games | p95 model latency over 10 s for 15 minutes, or p95 click-to-answer over 20 s | Provider status page, then `model_call` lines by step |
| Errors up | More than 5% of model calls with outcome `error` in 15 minutes, or ERROR log lines double the daily average | Which service and step; recent deploys |
| Spending | Daily model cost over the set limit, or one player using over 80% of the daily budget | `model_call` lines grouped by `player_id` |
| Attacks | More than 20 `rejected_input`, `rate_limited` or `login_failed` lines from one player or address in 10 minutes | The request IDs involved; consider a block |
| Safety | Any `key_leak_blocked`, `reply_rejected` or `allergy_check_failed` line | Open the trace for that request ID |
| A game is down | `/health/games` reports `not running` for 2 minutes | That service's window or container log |

## 3. Logs

Every service (gateway, mystery, kitchen, quiz) writes **structured logs: one JSON object per line**, to its window
and to `logs/<service>.log`. Files rotate at midnight UTC and are kept for 7 days, then deleted automatically.

| Field | Example |
|---|---|
| time, service, level | `2026-12-04T10:15:02.120Z`, `kitchen`, `INFO` |
| request_id (the same in every service for one click) | `req_8f2a0c41d9e3` |
| player_id (the Game ID, never the email) | `GA-7KQ2M9XA` |
| game and game ID | `quiz`, `3f9c...` |
| step and event | `panel`, `model_call` / `allergy_check_failed` |
| model, tokens, latency, cost | `gpt-6-luna`, `412`, `96`, `1830`, `0.0004` |
| outcome | `ok`, `error`, `rejected`, `refused` |

### What we log

- Every request: method, path, status code, latency and outcome.
- Every model call: game, step, model, input and output tokens, latency in milliseconds, cost and outcome.
- Every refusal, because they show attacks: `rejected_input` (with a reason such as `too_short`, `wrong_shape`,
  `too_large`, `bad_order`, never the text itself), `rate_limited` (with the rule), `login_failed`, `not_signed_in`,
  `path_refused`, `account_refused`, `move_refused`, `not_from_gateway` (a call to a game without the gateway's
  secret).
- Every failed safety check: `reply_rejected` (a model reply failed validation), `reply_fallback` (a suspect gave the
  safe fallback line), `budget_exceeded`, `safety_check_failed` (the harness's `never_in`), `key_leak_blocked`,
  `allergy_check_failed`, `round_disputed`, `round_skipped`, `question_retry`, `job_failed`, `model_unavailable`,
  `server_error` (the error type only, never its message).
- Game outcomes: `verdict` (won or lost, never the suspect or weapon), `critic_verdict` (score and pass),
  `job_finished` (served or refused), `round_scored`, `result_recorded` (once per finished game).

The harness (`harness/guard.py`) writes the refusal and safety lines itself, so every game that uses the harness
logs its failed checks in the same way.

### What we never log

Passwords, password hashes, session and refresh tokens, reset tokens, cookies, the internal secret, the model API
key, the JWT secret, email addresses, the killer, the weapon, the quiz answer key, and full prompts or replies for
ordinary traffic. `shared/logs.py` enforces this in two ways: any field whose name contains a word from
`NEVER_LOG` is dropped, and the values of the secret settings are replaced with `[hidden]` wherever they appear.
Long values are cut to 300 characters.

### Traces

Full prompts and replies go only to **Arize Phoenix**, self-hosted in Docker (`shared/tracing.py`). It listens on
`127.0.0.1` only, so only someone on the developer's own computer can open it, and it deletes traces after 7 days
(`PHOENIX_DEFAULT_RETENTION_POLICY_DAYS=7`). Tracing is off unless `PHOENIX_COLLECTOR_ENDPOINT` is set in `.env`,
and `shared/tracing.py` refuses any endpoint that is not on this machine. Each game sends to its own Phoenix project
(`ai-arcade-mystery`, `ai-arcade-kitchen`, `ai-arcade-quiz`; the gateway makes no model calls). Every trace carries
the request ID as its session ID, so a log line leads straight to its trace. CrewAI's own telemetry and cloud trace
prompt are switched off, so no prompt leaves the machine.

### Housekeeping

| What | How |
|---|---|
| Log rotation | `TimedRotatingFileHandler`: a new file at midnight UTC, 7 old files kept |
| Old file cleanup | `logs.delete_old_logs()` runs when each service starts and removes log files older than 7 days, in case a service was not running at midnight |
| Trace retention | Phoenix deletes traces older than 7 days on its own schedule |
| Proof | `py -3.12 logcheck.py secrets --also "<test password>"` scans every log file for the real `.env` secrets and the test password, and exits with 1 if one is found |
