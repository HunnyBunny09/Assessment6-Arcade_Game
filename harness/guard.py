import re

from pydantic import ValidationError

try:
    from logs import log_event
except ImportError:  # the harness still works without the shared logging module
    def log_event(*args, **kwargs):
        return None

MAX_INPUT = 200
CONTROL_CHARACTERS = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")
MAX_STEPS = 30
MAX_TOKENS_PER_GAME = 20000
MODEL_TIMEOUT_SECONDS = 30
SAFE_FALLBACKS = {"mystery": "unclear", "kitchen": None, "quiz": None}
MIN_INPUT = 2


class Rejected(ValueError):
    def __init__(self, message):
        super().__init__(message)
        self.message = message


class Leak(AssertionError):
    pass


def squeeze(text):
    return re.sub(r"\s+", " ", CONTROL_CHARACTERS.sub("", text)).strip()


def clean_input(text, limit=MAX_INPUT):
    if not isinstance(text, str):
        log_event("warning", "rejected_input", reason="not_text")
        raise Rejected("Please type some text.")
    original_length = len(text)
    text = squeeze(text)[:limit].strip()
    if len(text) < MIN_INPUT:
        log_event("warning", "rejected_input", reason="too_short", length=original_length)
        raise Rejected("That is too short. Please type a little more.")
    if original_length > limit:
        log_event("info", "input_cut", length=original_length, limit=limit)
    return text


def validate(reply, shape, game):
    try:
        if isinstance(reply, shape):
            return reply
        if isinstance(reply, str):
            return shape.model_validate_json(reply)
        return shape.model_validate(reply)
    except (ValidationError, ValueError, TypeError) as error:
        log_event("warning", "reply_rejected", game=game, shape=shape.__name__, error_type=type(error).__name__)
        return SAFE_FALLBACKS[game]


def within_budget(steps, tokens):
    ok = steps < MAX_STEPS and tokens < MAX_TOKENS_PER_GAME
    if not ok:
        log_event("warning", "budget_exceeded", steps=steps, tokens_used=tokens, max_steps=MAX_STEPS)
    return ok


def never_in(prompt, secrets):
    lowered = str(prompt).lower()
    for secret in secrets:
        if secret and str(secret).lower() in lowered:
            log_event("error", "safety_check_failed", check="never_in")
            raise Leak(f"A secret reached a prompt: {str(secret)[:40]!r}")
