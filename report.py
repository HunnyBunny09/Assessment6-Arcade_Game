import argparse
import csv
import json
import math
import os
import statistics
import sys
import time
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

import httpx

from arcade import setting

ROOT = Path(__file__).resolve().parent
REPORTS = ROOT / "reports"
RUNS_PER_GAME = 20
WARMUP_RUNS = 1
SPENDING_LIMIT_USD = 5.0
PRICE_INPUT_PER_M = float(setting("PRICE_INPUT_PER_M", "0"))
PRICE_OUTPUT_PER_M = float(setting("PRICE_OUTPUT_PER_M", "0"))
SERVICES = {"mystery": "http://127.0.0.1:8301", "kitchen": "http://127.0.0.1:8302", "quiz": "http://127.0.0.1:8303"}
PLAYER = "cost-report"
REQUEST_TIMEOUT_SECONDS = 180
KITCHEN_WAIT_SECONDS = 600
POLL_SECONDS = 0.5
SETTLE_SECONDS = 0.3
QUESTION = "Where were you between eleven o'clock and midnight?"
SCENARIOS = {
    "mystery": [
        ("start", {}),
        ("ask", {"suspect": "s1", "question": QUESTION}),
        ("ask", {"suspect": "s3", "question": QUESTION}),
        ("ask", {"suspect": "s5", "question": QUESTION}),
        ("search", {"room": "r1"}),
        ("files", {"question": "When was the time of death?"}),
        ("accuse", {"suspect": "s1", "weapon": "w1"}),
        ("confirm", {"confirmed": True}),
    ],
    "kitchen": [
        ("order", {"ingredients": ["rice", "eggs", "spinach", "garlic", "onion"], "allergies": [], "servings": 2}),
    ],
    "quiz": [("start", {"topic": "World geography"})]
    + [("answer", {"choice": 0}), ("next", {})] * 4
    + [("answer", {"choice": 0})],
}
EXPECTED_CALLS = {"mystery": 5, "kitchen": 3, "quiz": 10}
COLUMNS = ["game", "run", "step", "started_at", "ended_at", "latency_s", "input_tokens", "output_tokens",
           "cost_usd", "outcome", "retries", "model"]
TIMINGS = {}
TRANSPORT = None


class RunFailed(RuntimeError):
    pass


def percentile(values, share):
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, math.ceil(share * len(ordered)) - 1)
    return ordered[index]


def cost(call):
    return (call["input_tokens"] * PRICE_INPUT_PER_M + call["output_tokens"] * PRICE_OUTPUT_PER_M) / 1_000_000


def calls_file():
    name = os.environ.get("RECORD_FILE", "").strip()
    return Path(name) if name else REPORTS / "calls.jsonl"


def load_calls():
    path = calls_file()
    if not path.exists():
        return []
    calls = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            calls.append(json.loads(line))
    return calls


def checked(response):
    if response.status_code >= 400:
        try:
            message = response.json().get("message", "")
        except ValueError:
            message = response.text[:200]
        raise RunFailed(f"{response.status_code}: {message}")
    return response


def mystery_step(http, action, body, state):
    if action == "start":
        state["id"] = checked(http.post("/games", json=body)).json()["id"]
    elif action in {"ask", "compare"}:
        with http.stream("POST", f"/games/{state['id']}/{action}", json=body) as response:
            checked(response)
            for line in response.iter_lines():
                if line and json.loads(line).get("type") == "error":
                    raise RunFailed(json.loads(line).get("message", "model error"))
    else:
        checked(http.post(f"/games/{state['id']}/{action}", json=body))


def kitchen_step(http, action, body, state):
    order = checked(http.post("/orders", json=body)).json()
    deadline = time.time() + KITCHEN_WAIT_SECONDS
    while not order["finished"]:
        if time.time() > deadline:
            raise RunFailed("the dish took too long")
        time.sleep(POLL_SECONDS)
        order = checked(http.get(f"/orders/{order['id']}")).json()
    if order["status"] == "failed":
        raise RunFailed(order.get("reason") or "the kitchen failed")


def quiz_step(http, action, body, state):
    if action == "start":
        state["id"] = checked(http.post("/games", json=body)).json()["id"]
    else:
        checked(http.post(f"/games/{state['id']}/{action}", json=body or None))


STEPS = {"mystery": mystery_step, "kitchen": kitchen_step, "quiz": quiz_step}


def play_one(game, scenario):
    headers = {"x-internal-secret": setting("INTERNAL_SECRET"), "x-player-id": PLAYER}
    started = time.time()
    actions, problem, state = [], "", {}
    try:
        with httpx.Client(base_url=SERVICES[game], headers=headers, timeout=REQUEST_TIMEOUT_SECONDS,
                          transport=TRANSPORT) as http:
            for action, body in scenario:
                clicked = time.time()
                STEPS[game](http, action, body, state)
                actions.append(time.time() - clicked)
    except (RunFailed, httpx.HTTPError) as error:
        problem = str(error)[:200]
    ended = time.time()
    time.sleep(SETTLE_SECONDS)
    calls = [call for call in load_calls() if call["game"] == game and started <= call["started"] <= ended]
    return {"calls": calls, "seconds": ended - started, "actions": actions, "problem": problem}


def stamp(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).isoformat(timespec="milliseconds")


def moment(text):
    return datetime.fromisoformat(text).timestamp()


def rows_for(game, run, calls):
    rows = []
    for call in sorted(calls, key=lambda item: item["started"]):
        rows.append({
            "game": game, "run": run, "step": call["step"],
            "started_at": stamp(call["started"]), "ended_at": stamp(call["ended"]),
            "latency_s": round(call["ended"] - call["started"], 3),
            "input_tokens": int(call["input_tokens"]), "output_tokens": int(call["output_tokens"]),
            "cost_usd": round(cost(call), 8), "outcome": call["outcome"], "retries": int(call["retries"]),
            "model": call["model"],
        })
    return rows


def summarise(game, calls):
    runs = sorted({row["run"] for row in calls})
    by_run = {run: [row for row in calls if row["run"] == run] for run in runs}
    latencies = [row["latency_s"] for row in calls]
    game_seconds = [max(moment(r["ended_at"]) for r in rows) - min(moment(r["started_at"]) for r in rows)
                    for rows in by_run.values()]
    costs = [sum(row["cost_usd"] for row in rows) for rows in by_run.values()]
    mean = lambda values: statistics.fmean(values) if values else 0.0
    return {
        "runs": len(runs),
        "calls_avg": round(mean([len(rows) for rows in by_run.values()]), 3),
        "calls_max": max((len(rows) for rows in by_run.values()), default=0),
        "latency_call_avg": round(mean(latencies), 3),
        "latency_call_p50": round(percentile(latencies, 0.5), 3),
        "latency_call_p95": round(percentile(latencies, 0.95), 3),
        "latency_game_avg": round(mean(game_seconds), 3),
        "latency_game_p95": round(percentile(game_seconds, 0.95), 3),
        "tokens_in_avg": round(mean([sum(r["input_tokens"] for r in rows) for rows in by_run.values()]), 1),
        "tokens_out_avg": round(mean([sum(r["output_tokens"] for r in rows) for rows in by_run.values()]), 1),
        "cost_game_avg": round(mean(costs), 8),
        "cost_game_max": round(max(costs, default=0.0), 8),
        "error_rate": round(sum(1 for row in calls if row["outcome"] != "ok") / len(calls), 4) if calls else 0.0,
        "retry_rate": round(sum(1 for row in calls if row["retries"] > 0) / len(calls), 4) if calls else 0.0,
    }


def player_latency(game):
    runs = [timing for (name, _), timing in TIMINGS.items() if name == game]
    actions = [seconds for timing in runs for seconds in timing["actions"]]
    whole = [timing["seconds"] for timing in runs]
    return {"action_p50": round(percentile(actions, 0.5), 3), "action_p95": round(percentile(actions, 0.95), 3),
            "game_avg": round(statistics.fmean(whole), 3) if whole else 0.0,
            "game_p95": round(percentile(whole, 0.95), 3),
            "failed_runs": sum(1 for timing in runs if timing["problem"])}


def money(value):
    return f"${value:,.4f}" if value < 1 else f"${value:,.2f}"


def write_report(rows, note=""):
    REPORTS.mkdir(exist_ok=True)
    today = date.today().isoformat()
    previous_path = REPORTS / "summary.json"
    previous = json.loads(previous_path.read_text(encoding="utf-8")) if previous_path.exists() else None
    with (REPORTS / f"cost_report_{today}.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    games = [game for game in SCENARIOS if any(row["game"] == game for row in rows)]
    summaries = {game: summarise(game, [row for row in rows if row["game"] == game]) for game in games}
    models = Counter(row["model"] for row in rows)
    summary = {"price_input_per_m": PRICE_INPUT_PER_M, "price_output_per_m": PRICE_OUTPUT_PER_M,
               "model": models.most_common(1)[0][0] if models else "", "date": today, **summaries}
    previous_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (REPORTS / f"cost_report_{today}.md").write_text(markdown(summary, summaries, rows, previous, note),
                                                     encoding="utf-8")
    return summary


def markdown(summary, summaries, rows, previous, note):
    lines = [f"# Cost and latency report, {summary['date']}", "",
             f"Model: `{summary['model']}`. Prices from `.env`: {money(PRICE_INPUT_PER_M)} per million input "
             f"tokens, {money(PRICE_OUTPUT_PER_M)} per million output tokens. One warm-up game per game was "
             f"played first and is not counted. Token counts come from the model's own replies.", ""]
    if summary["model"] == "fake":
        lines += ["**This run used the practice model.** It checks that the script works, but its tokens and "
                  "costs are zero and its latencies are not a real model's. Run again with a real model for the "
                  "hand-in.", ""]
    if note:
        lines += [f"**{note}**", ""]
    for game, figures in summaries.items():
        felt = player_latency(game)
        lines += [f"## {game}", "", "| Measure | Value |", "|---|---|",
                  f"| Runs counted | {figures['runs']} |",
                  f"| Model calls per game | average {figures['calls_avg']}, maximum {figures['calls_max']} |",
                  f"| Latency per call (s) | average {figures['latency_call_avg']}, p50 {figures['latency_call_p50']}, "
                  f"p95 {figures['latency_call_p95']} |",
                  f"| Latency per player action, click to answer (s) | p50 {felt['action_p50']}, p95 {felt['action_p95']} |",
                  f"| Latency per whole game, first call to last (s) | average {figures['latency_game_avg']}, "
                  f"p95 {figures['latency_game_p95']} |",
                  f"| Whole game as the player waits, wall clock (s) | average {felt['game_avg']}, p95 {felt['game_p95']} |",
                  f"| Tokens per game | input {figures['tokens_in_avg']}, output {figures['tokens_out_avg']} |",
                  f"| Cost per game | average {money(figures['cost_game_avg'])}, most expensive run "
                  f"{money(figures['cost_game_max'])} |",
                  f"| Error rate / retry rate | {figures['error_rate']:.1%} / {figures['retry_rate']:.1%} of calls |",
                  f"| Runs that did not finish | {felt['failed_runs']} |", ""]
    if summaries:
        average = statistics.fmean(figures["cost_game_avg"] for figures in summaries.values())
        steps = Counter()
        for row in rows:
            steps[f"{row['game']} / {row['step']}"] += row["cost_usd"]
        top_step = steps.most_common(1)[0][0] if steps else "none"
        lines += ["## Whole arcade", "", "| Measure | Value |", "|---|---|",
                  f"| Average cost per game (all three games weighted equally) | {money(average)} |",
                  f"| Estimated cost per 100 games | {money(average * 100)} |",
                  f"| Estimated cost per 1,000 games | {money(average * 1000)} |", "",
                  f"In plain words: at today's prices, 1,000 games spread evenly over the three games would cost "
                  f"about {money(average * 1000)} in model fees. The step that costs the most in total is "
                  f"**{top_step}**.", ""]
    if previous:
        lines += ["## Compared with the previous run", "", "| Game | Cost per game before | Cost per game now | "
                  "Call p95 before (s) | Call p95 now (s) |", "|---|---|---|---|---|"]
        for game, figures in summaries.items():
            before = previous.get(game, {})
            lines.append(f"| {game} | {money(before.get('cost_game_avg', 0.0))} | {money(figures['cost_game_avg'])} | "
                         f"{before.get('latency_call_p95', '-')} | {figures['latency_call_p95']} |")
        lines += ["", f"Previous run: {previous.get('date', '?')} with model `{previous.get('model', '?')}`.", ""]
    lines += ["## How the numbers were measured", "",
              "- One CSV row per recorded model step. Midnight Mansion records every model call. Fridge Wars "
              "records each crew step (inspect, cook, judge); the cook step contains two agent calls. Quiz "
              "Showdown records each question-writer run and each panel run; the panel run contains five "
              "agents answering in parallel.",
              "- Latency per whole game in `summary.json` is measured from the CSV (first model call start to "
              "last model call end), so it can be recomputed from the CSV. The wall-clock line also includes "
              "time spent outside the model.",
              "- Percentiles use the nearest-rank method.", ""]
    return "\n".join(lines)


def expected_calls(runs):
    return {game: EXPECTED_CALLS[game] * (runs + WARMUP_RUNS) for game in SCENARIOS}


def services_running():
    down = []
    for game, address in SERVICES.items():
        try:
            with httpx.Client(transport=TRANSPORT, timeout=3) as http:
                status = http.get(address + "/health").status_code
            if status != 200:
                down.append(game)
        except httpx.HTTPError:
            down.append(game)
    return down


def main(argv=None):
    parser = argparse.ArgumentParser(description="Play fixed games and report cost and latency.")
    parser.add_argument("--runs", type=int, default=RUNS_PER_GAME)
    parser.add_argument("--limit", type=float, default=SPENDING_LIMIT_USD)
    parser.add_argument("--yes", action="store_true", help="skip the Continue? question")
    args = parser.parse_args(argv)
    expected = expected_calls(args.runs)
    print(f"Plan: {WARMUP_RUNS} warm-up game plus {args.runs} counted games for each of {', '.join(SCENARIOS)}.")
    for game, count in expected.items():
        print(f"  {game}: about {count} model calls")
    print(f"  total: about {sum(expected.values())} model calls (more if a step retries or a dish is redone)")
    print(f"Spending limit: {money(args.limit)}. Prices: {money(PRICE_INPUT_PER_M)} in / "
          f"{money(PRICE_OUTPUT_PER_M)} out per million tokens.")
    down = services_running()
    if down:
        print("Not running: " + ", ".join(down) + ". Start the services with start_report.cmd first.")
        return 1
    if not args.yes and input("Continue? (y/n) ").strip().lower() != "y":
        print("Stopped. Nothing was played.")
        return 0
    path = calls_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("", encoding="utf-8")
    rows, spent, note = [], 0.0, ""
    TIMINGS.clear()
    for game, scenario in SCENARIOS.items():
        for number in range(WARMUP_RUNS + args.runs):
            run = play_one(game, scenario)
            spent += sum(cost(call) for call in run["calls"])
            label = "warm-up" if number < WARMUP_RUNS else f"run {number - WARMUP_RUNS + 1}"
            print(f"{game} {label}: {len(run['calls'])} calls, {run['seconds']:.1f}s, total spent {money(spent)}"
                  + (f", problem: {run['problem']}" if run["problem"] else ""))
            if number == 0 and not run["calls"]:
                print("No model calls were recorded. Start the services with start_report.cmd so they write "
                      f"to {path}.")
                return 1
            if number >= WARMUP_RUNS:
                counted = number - WARMUP_RUNS + 1
                rows.extend(rows_for(game, counted, run["calls"]))
                TIMINGS[(game, counted)] = run
            if spent > args.limit:
                note = f"Stopped early: the spending limit of {money(args.limit)} was passed during {game} {label}."
                break
        if note:
            break
    summary = write_report(rows, note)
    print(note or "Finished all runs.")
    print(f"Wrote reports/cost_report_{summary['date']}.md, .csv and reports/summary.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
