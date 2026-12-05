# Developing PlayHaven Arcade

## You need

Python 3.12, Node.js 22 (22.21 or newer), Docker, Git. The commands below are for Windows Command Prompt.

## Folder map

| Folder or file | What it is |
|---|---|
| `gateway/` | FastAPI gateway on 8300: accounts, JWT, rate limits, allow-list proxy to the games, leaderboards |
| `mystery/` | Midnight Mansion on 8301 (LangChain + LangGraph) |
| `kitchen/` | Fridge Wars on 8302 (CrewAI) |
| `quiz/` | Quiz Showdown on 8303 (Google ADK) |
| `shared/` | Settings, logging, trace and call recording used by every service |
| `harness/` | `guard.py`: input cleaning, output checks, budgets, secret-leak check |
| `web/` | Nuxt 4 app (port 3100) and its `/api` server routes |
| `evals/` | Evaluation harness: cases, graders, results |
| `report.py`, `reports/` | Cost and latency report |
| `docker-compose.yml`, `Dockerfile.*`, `docker/` | The whole system with one command |
| `arcade.json` | Where pages and endpoints are, for the automatic checker |

## Option A: everything in Docker

```
docker compose up --build
```

Open http://localhost:3100. See `README.md` for using a real model.

## Option B: run the pieces yourself (for changing code)

1. Create your settings file. Copy `.env.example` to `.env` and fill in every name. Use `LLM_PROVIDER=fake` for the free
   practice model. `JWT_SECRET` and `INTERNAL_SECRET` should be long random strings. Never commit `.env`.
2. Start the support services (PostgreSQL, Redis, test mailbox):
   ```
   docker run -d --name arcade-db -e POSTGRES_USER=arcade -e POSTGRES_PASSWORD=choose_a_password -e POSTGRES_DB=arcade -p 5434:5432 postgres:17
   docker run -d --name arcade-redis -p 6379:6379 redis:7-alpine
   docker run -d --name arcade-mail -p 1025:1025 -p 8025:8025 axllent/mailpit
   ```
   Put the matching `DATABASE_URL` (`postgresql+psycopg://arcade:<password>@127.0.0.1:5434/arcade`),
   `REDIS_URL` (`redis://127.0.0.1:6379/0`) and `MAIL_HOST=127.0.0.1`, `MAIL_PORT=1025` in `.env`.
3. Create the Python environments (one per service):
   ```
   setup_dev.cmd
   ```
4. Start the four services:
   ```
   start_dev.cmd
   ```
5. Start the web app:
   ```
   cd web
   npm install
   npm run dev
   ```
   Open http://localhost:3100.

**Stop:** close each service window (or `Ctrl+C`), stop `npm run dev` with `Ctrl+C`, and `docker stop arcade-db arcade-redis arcade-mail`.

## Tests

| What | Command |
|---|---|
| Gateway | `cd gateway` then `.venv\Scripts\python.exe -m pytest tests -v` |
| One game | `cd mystery` (or `kitchen`, `quiz`) then `.venv\Scripts\python.exe -m pytest tests -v` |
| Harness helpers | `cd harness` then `..\mystery\.venv\Scripts\python.exe -m pytest tests -v` |
| Report and log checks | from the repo folder: `mystery\.venv\Scripts\python.exe -m pytest tests -v` |
| Web app | `cd web` then `npm test` |
| **Evaluation harness** | `python evals\run.py --model fake` (free). `--model real` uses the model in `.env` |

Run the tests and the eval harness before every pull request. Gateway tests that touch PostgreSQL and Redis need the
containers from step 2 and the `TEST_DATABASE_URL` / `TEST_REDIS_URL` names in `.env`.

## Cost report

```
python report.py --runs 20 --yes
```

This plays 20 games per title with the model in `.env` and writes `reports/cost_report_<date>.md`, `.csv` and
`summary.json`. It costs real money with a real model.

## Adding a game

1. Make a folder with a FastAPI `main.py` that listens on the next free port (8304) and protects every route with
   `from_gateway` from `shared/arcade.py`. Keep the rules, scoring and limits in Python.
2. Use `harness/guard.py` for input cleaning, output checks and budgets, and `shared/logs.py` for logging.
3. Register it in the gateway: the game's URL in `gateway/proxy.py` and its allowed routes in the same file.
4. Add the same routes to `web/server/utils/paths.ts` and a page under `web/app/pages/games/`.
5. Add 20 or more cases to `evals/cases/<game>.json` (normal, edge and attack), tests in its own `tests/` folder, a
   section in `HARNESS.md`, and an entry in `arcade.json`.

## Rules for collaborators

- Join by forking the repository and opening a pull request, or be added as a collaborator.
- Work on a branch. **Never push straight to `main`.**
- Run the tests and the eval harness before each pull request.
- **Never commit `.env`**, keys, passwords, databases or logs. Only `.env.example` (names, no values) is committed.
- The browser talks only to the Nuxt `/api` routes. Do not put keys, tokens or scores in front-end code.
- Do not change a game's rules or scoring without updating its tests and `HARNESS.md`.
