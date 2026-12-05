import json
import os
import threading
import time
from pathlib import Path

CALLS = []
ROOT = Path(__file__).resolve().parent.parent
LOCK = threading.Lock()


def record_file():
    name = os.environ.get("RECORD_FILE", "").strip()
    if not name:
        return None
    path = Path(name)
    return path if path.is_absolute() else ROOT / path


def record(game, step, started, input_tokens, output_tokens, model, outcome="ok", retries=0):
    ended = time.time()
    call = {
        "game": game, "step": step, "started": started, "ended": ended, "seconds": ended - started,
        "input_tokens": input_tokens, "output_tokens": output_tokens,
        "model": model, "outcome": outcome, "retries": retries,
    }
    CALLS.append(call)
    path = record_file()
    if path is not None:
        with LOCK:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(call) + "\n")
    log_model_call(call)


def log_model_call(call):
    try:
        import logs
    except ImportError:
        return
    logs.log_event("info" if call["outcome"] == "ok" else "warning", "model_call",
                   game=call["game"], step=call["step"], model=call["model"],
                   input_tokens=call["input_tokens"], output_tokens=call["output_tokens"],
                   latency_ms=round(call["seconds"] * 1000),
                   cost_usd=logs.cost_usd(call["input_tokens"], call["output_tokens"]),
                   outcome=call["outcome"], retries=call["retries"])
