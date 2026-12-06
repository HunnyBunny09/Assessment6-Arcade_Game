# PlayHaven Arcade

Three AI mini games in one retro arcade, each built with a different agent framework.

| Game | What you do | Framework |
|---|---|---|
| **Midnight Mansion** | Question five suspects, search rooms, then accuse the killer | LangChain + LangGraph |
| **Fridge Wars** | Pick ingredients and get cooked and judged by a team of chefs | CrewAI |
| **Quiz Showdown** | Answer five rounds against three AI contestants | Google ADK |

In every game the AI writes the content (suspect answers, recipes, questions). **Python code makes every decision**:
rules, scores, timers, limits and judging. The page never sends a score; the games decide it.

## Play it (one command, no API key)

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/) running.

```
git clone https://github.com/HunnyBunny09/Assessment6-Arcade_Game.git
cd Assessment6-Arcade_Game
docker compose up --build
```

The first build takes several minutes. When it stops printing, open **http://localhost:3100**, create an account
and pick a game. By default the games use a free practice model, so the answers are simple but everything works.

- "Forgot password" emails land in a test mailbox at http://localhost:8025.
- To use a real model, create a file named `.env` next to `docker-compose.yml` with `LLM_PROVIDER`, `LLM_MODEL`,
  `LLM_API_KEY` (and `LLM_BASE_URL` if your provider needs it), then run the command again. Never commit that file.
- Stop with `Ctrl+C`, then `docker compose down`. Add `-v` to also delete saved accounts and games.

### Player installers (Windows and Linux)

No Python, Node or Docker is needed. Download from the repository's **Releases** page (right side of the GitHub page):

- **Windows:** `PlayHavenArcade-Setup-<version>-windows.exe`. Run it, then open **PlayHaven Arcade** from the Start menu.
- **Linux (Ubuntu/Debian):** `playhaven-arcade_<version>_amd64.deb`. Install with `sudo apt install ./playhaven-arcade_<version>_amd64.deb`.

On first run a window asks for your model key. Press **Test key** to check it, then **Save**. The arcade opens at http://localhost:3100.
Your key and data stay on your computer (`%APPDATA%\PlayHavenArcade` on Windows, `~/.local/share/playhaven-arcade` on Linux).
Errors such as a wrong password appear in a popup box. Logs are in the same folder, under `logs`.

If the Docker command above is easier for you, it still works. Developers: see `DEVELOPING.md`.

## Troubleshooting

| Problem | What to do |
|---|---|
| `docker compose` is not recognised | Install Docker Desktop and start it, then open a new terminal |
| Page does not open | Wait until the build stops printing; check `docker compose ps` shows `api` and `web` as running |
| Port 3100 is busy | Close the program using it, or stop any other copy of the arcade |
| Answers look very simple | You are on the practice model. Add a real model in `.env` (see above) |
| "Password reset is off" | Forgot password needs the mail service. Mails appear at http://localhost:8025 |
| Too many attempts message | Sign-in, sign-up and game actions are rate limited. Wait for the time shown and try again |

## What a game costs

Measured on 2026-12-04 with the model `gpt-6-luna` ($0.10 per million input tokens, $0.50 per million output
tokens), 20 full games per title. Full tables: `reports/cost_report_2026-12-04.md`.

| Game | Model calls per game | Average time | Average cost | Highest cost |
|---|---|---|---|---|
| Midnight Mansion | 5.0 | 6.8 s | $0.000305 | $0.000379 |
| Fridge Wars | 5.4 | 24.8 s | $0.001110 | $0.001585 |
| Quiz Showdown | 10.0 | 13.1 s | $0.001002 | $0.001032 |

Per 1,000 games that is about $0.31, $1.11 and $1.00. No failed calls in these 60 runs.

## More

- `DEVELOPING.md`: set up, run, test, add a game, collaborator rules
- `ARCHITECTURE.md`: how the pieces fit together
- `HARNESS.md`: the safety rules around each model, with one attack per game
- `SECURITY.md`, `PRODUCTION.md`: transport security, logs, cost and quality in production
- `evals/README.md`: the evaluation harness (`python evals/run.py --model fake`)
