"""Inspect the arcade logs (Stage 11).

  py -3.12 logcheck.py follow req_1a2b3c4d5e6f     every line for one click, across all services, in time order
  py -3.12 logcheck.py refusals                    rejected input, failed safety checks, rate limits, errors
  py -3.12 logcheck.py secrets --also "MyTestPassword-1"
                                                   search every log file for the real secrets in .env (and any
                                                   extra values you pass). Prints WHERE a secret was found, never
                                                   the secret itself. Exit code 1 if anything is found.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG_FOLDER = ROOT / "logs"
SECRET_SETTINGS = ["LLM_API_KEY", "JWT_SECRET", "INTERNAL_SECRET", "OPENAI_API_KEY", "GOOGLE_API_KEY"]
FORBIDDEN_FIELDS = {"password", "email", "prompt", "cookie", "authorization", "killer", "solution", "api_key"}
REFUSALS = {"rejected_input", "reply_rejected", "reply_fallback", "budget_exceeded", "safety_check_failed",
            "key_leak_blocked", "allergy_check_failed", "rate_limited", "login_failed", "not_signed_in",
            "path_refused", "not_from_gateway", "account_refused", "move_refused", "round_skipped",
            "round_disputed", "job_failed", "server_error", "model_unavailable"}


def log_files():
    return sorted(LOG_FOLDER.glob("*.log*")) if LOG_FOLDER.exists() else []


def read_lines():
    for path in log_files():
        for number, raw in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            try:
                yield path.name, number, raw, json.loads(raw)
            except ValueError:
                yield path.name, number, raw, None


def env_secrets():
    found = {}
    env = ROOT / ".env"
    if env.exists():
        for raw in env.read_text(encoding="utf-8").splitlines():
            name, _, value = raw.partition("=")
            value = value.strip().strip('"').strip("'")
            if name.strip() in SECRET_SETTINGS and len(value) >= 8:
                found[name.strip()] = value
    return found


def short(line):
    skip = {"time", "service", "level", "event", "request_id", "player_id"}
    extra = " ".join(f"{k}={v}" for k, v in line.items() if k not in skip)
    return f"{line['time']}  {line['service']:<8} {line['level']:<7} {line['event']:<22} {extra}"


def follow(request_id):
    found = sorted((line for _, _, _, line in read_lines() if line and line.get("request_id") == request_id),
                   key=lambda line: line["time"])
    for line in found:
        print(short(line))
    services = sorted({line["service"] for line in found})
    print(f"\n{len(found)} lines for {request_id} across: {', '.join(services) or 'nothing'}")
    return 0 if found else 1


def refusals():
    count = 0
    for _, _, _, line in read_lines():
        if line and (line.get("event") in REFUSALS or line.get("level") in {"ERROR"}):
            print(short(line))
            count += 1
    print(f"\n{count} refusals or errors")
    return 0


def secrets(also):
    targets = {name: value for name, value in env_secrets().items()}
    for index, value in enumerate(also, 1):
        targets[f"--also #{index}"] = value
    problems = 0
    lines_read = 0
    for name, number, raw, line in read_lines():
        lines_read += 1
        for label, value in targets.items():
            if value and value in raw:
                print(f"FOUND {label} in {name} line {number}")
                problems += 1
        if line:
            for field in line:
                if any(word in field.lower() for word in FORBIDDEN_FIELDS):
                    print(f"FOUND forbidden field '{field}' in {name} line {number}")
                    problems += 1
    print(f"\nChecked {lines_read} lines in {len(log_files())} files for {len(targets)} secret values.")
    if lines_read == 0:
        print("SECRETS: NOT CHECKED (no log lines found). Start the services and play first.")
        return 2
    print("SECRETS: FAIL" if problems else "SECRETS: PASS (no secret found)")
    return 1 if problems else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Inspect the arcade logs.")
    sub = parser.add_subparsers(dest="command", required=True)
    one = sub.add_parser("follow")
    one.add_argument("request_id")
    sub.add_parser("refusals")
    check = sub.add_parser("secrets")
    check.add_argument("--also", action="append", default=[], help="another value that must never be logged")
    args = parser.parse_args(argv)
    if args.command == "follow":
        return follow(args.request_id)
    if args.command == "refusals":
        return refusals()
    return secrets(args.also)


if __name__ == "__main__":
    sys.exit(main())
