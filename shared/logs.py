import contextvars
from contextlib import nullcontext
import json
import logging
import os
import re
import sys
import time
import uuid
from contextvars import ContextVar
from datetime import datetime, timezone
from logging.handlers import TimedRotatingFileHandler
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Set once per service from the environment (start_dev.cmd sets it for each window); the folder name is the fallback.
SERVICE_NAME = os.environ.get("SERVICE_NAME", "").strip() or Path.cwd().name
# Any field whose NAME contains one of these words is dropped before the line is written.
NEVER_LOG = {"password", "token", "api_key", "secret", "authorization", "cookie", "prompt", "email", "key",
             "answer", "solution", "killer", "instruction", "question_card"}
# Number-only counters that contain a NEVER_LOG word ("token") but hold no secret. Kept only when they are numbers.
COUNTER_FIELDS = {"input_tokens", "output_tokens", "tokens_used"}
MAX_FIELD_LENGTH = 300
LOG_FOLDER = ROOT / "logs"
KEEP_DAYS = 7
REQUEST_ID_PATTERN = re.compile(r"req_[0-9a-f]{12}")
PLAYER_ID_PATTERN = re.compile(r"[A-Za-z0-9_-]{1,40}")
HIDDEN = "[hidden]"
SECRET_SETTINGS = ["LLM_API_KEY", "JWT_SECRET", "INTERNAL_SECRET", "OPENAI_API_KEY", "GOOGLE_API_KEY"]
CONTEXT = ContextVar("arcade_log_context", default=None)
# Set by shared/tracing.py when tracing is on: tags every trace with the request ID so a log line leads to its trace.
REQUEST_SCOPE = None
_logger = None


def new_request_id():
    return "req_" + uuid.uuid4().hex[:12]


def valid_request_id(value):
    return value if isinstance(value, str) and REQUEST_ID_PATTERN.fullmatch(value) else None


def valid_player_id(value):
    return value if isinstance(value, str) and PLAYER_ID_PATTERN.fullmatch(value) else None


def start_request(request_id=None, player_id=None):
    context = {"request_id": request_id or new_request_id(), "player_id": player_id}
    CONTEXT.set(context)
    return context


def set_player(player_id):
    context = CONTEXT.get()
    if context is not None:
        context["player_id"] = player_id


def current_request_id():
    context = CONTEXT.get()
    return context["request_id"] if context else None


def in_this_request(function):
    """Wrap a function so a background thread keeps the request ID of the click that started it."""
    copied = contextvars.copy_context()
    return lambda *args, **kwargs: copied.run(function, *args, **kwargs)


def secret_values():
    values = []
    for name in SECRET_SETTINGS:
        value = os.environ.get(name, "").strip()
        if len(value) >= 8:
            values.append(value)
    return values


def scrub(text):
    for value in secret_values():
        text = text.replace(value, HIDDEN)
    return text


def clean_fields(fields):
    cleaned = {}
    for name, value in fields.items():
        lowered = str(name).lower()
        is_counter = lowered in COUNTER_FIELDS and isinstance(value, int) and not isinstance(value, bool)
        if not is_counter and any(word in lowered for word in NEVER_LOG):
            continue
        if isinstance(value, (int, float, bool)) or value is None:
            cleaned[name] = value
            continue
        text = value if isinstance(value, str) else json.dumps(value, default=str)
        text = scrub(text)
        cleaned[name] = text if len(text) <= MAX_FIELD_LENGTH else text[:MAX_FIELD_LENGTH] + "...[cut]"
    return cleaned


def delete_old_logs(folder=None, keep_days=KEEP_DAYS, now=None):
    """Housekeeping: remove log files older than keep_days (rotation only runs while a service is up)."""
    folder = Path(folder or LOG_FOLDER)
    if not folder.exists():
        return []
    limit = (now or time.time()) - keep_days * 86400
    removed = []
    for path in folder.glob("*.log*"):
        if path.is_file() and path.stat().st_mtime < limit:
            try:
                path.unlink()
                removed.append(path.name)
            except OSError:
                pass
    return removed


def logger():
    global _logger
    if _logger is not None:
        return _logger
    _logger = logging.getLogger("arcade.events")
    _logger.setLevel(logging.INFO)
    _logger.propagate = True
    if not _logger.handlers:
        console = logging.StreamHandler(sys.stdout)
        console.setFormatter(logging.Formatter("%(message)s"))
        _logger.addHandler(console)
        if os.environ.get("LOG_TO_FILE", "1") != "0":
            LOG_FOLDER.mkdir(exist_ok=True)
            delete_old_logs(LOG_FOLDER)
            rotating = TimedRotatingFileHandler(LOG_FOLDER / f"{SERVICE_NAME}.log", when="midnight", utc=True,
                                                backupCount=KEEP_DAYS, encoding="utf-8")
            rotating.setFormatter(logging.Formatter("%(message)s"))
            _logger.addHandler(rotating)
    return _logger


def log_event(level, event, request_id=None, **fields):
    context = CONTEXT.get() or {}
    line = {
        "time": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        "service": SERVICE_NAME,
        "level": level.upper(),
        "event": event,
        "request_id": request_id or context.get("request_id"),
        "player_id": context.get("player_id"),
        **clean_fields(fields),
    }
    try:
        logger().log(getattr(logging, level.upper(), logging.INFO), json.dumps(line, default=str))
    except Exception:
        pass  # a broken log handler must never break a game
    return line


def cost_usd(input_tokens, output_tokens):
    try:
        per_input = float(os.environ.get("PRICE_INPUT_PER_M", "0") or 0)
        per_output = float(os.environ.get("PRICE_OUTPUT_PER_M", "0") or 0)
    except ValueError:
        return 0.0
    return round((input_tokens * per_input + output_tokens * per_output) / 1_000_000, 8)


def timed_model_call(game, step, request_id, call):
    """Time one model call. recorder.record writes the model_call log line, so the report and the logs agree."""
    from arcade import llm_settings
    from recorder import record

    if request_id and not current_request_id():
        start_request(request_id)
    started = time.time()
    model = llm_settings()["LLM_MODEL"]
    try:
        result = call()
    except Exception:
        record(game, step, started, 0, 0, model, outcome="error")
        raise
    usage = getattr(result, "usage_metadata", None) or {}
    record(game, step, started, usage.get("input_tokens", 0), usage.get("output_tokens", 0), model)
    return result


def add_request_logging(app, read_player=False):
    """One 'request' line per HTTP call. The gateway makes the request ID; games reuse the gateway's header."""

    @app.middleware("http")
    async def request_logging(request, call_next):
        request_id = valid_request_id(request.headers.get("x-request-id")) or new_request_id()
        player = valid_player_id(request.headers.get("x-player-id")) if read_player else None
        start_request(request_id, player)
        started = time.perf_counter()
        fields = {"method": request.method, "path": request.url.path}
        scope = REQUEST_SCOPE(request_id) if REQUEST_SCOPE else nullcontext()
        try:
            with scope:
                response = await call_next(request)
        except Exception as error:
            log_event("error", "request", status=500, outcome="error", error_type=type(error).__name__,
                      latency_ms=round((time.perf_counter() - started) * 1000), **fields)
            raise
        status = response.status_code
        level = "error" if status >= 500 else "warning" if status >= 400 else "info"
        log_event(level, "request", status=status, outcome="ok" if status < 400 else "refused",
                  latency_ms=round((time.perf_counter() - started) * 1000), **fields)
        response.headers["X-Request-ID"] = request_id
        return response

    log_event("info", "service_started", request_id="startup", log_folder=str(LOG_FOLDER),
              keep_days=KEEP_DAYS)
    return request_logging
