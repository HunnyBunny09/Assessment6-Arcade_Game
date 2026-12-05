import os

import arcade  # loads .env first, so the tracing switch below can see it

# CrewAI's own telemetry and its "View trace?" prompt send data off this machine and pause each run.
# Our traces go only to the local Phoenix (shared/tracing.py), so OpenTelemetry stays on when that is set.
for name in ("CREWAI_DISABLE_TELEMETRY", "CREWAI_DISABLE_TRACKING"):
    os.environ.setdefault(name, "true")
os.environ.setdefault("CREWAI_TRACING_ENABLED", "false")
if not os.environ.get("PHOENIX_COLLECTOR_ENDPOINT", "").strip():
    os.environ.setdefault("OTEL_SDK_DISABLED", "true")

from crewai import LLM

try:
    from crewai import BaseLLM
except ImportError:
    from crewai.llms.base_llm import BaseLLM

import guard
from arcade import is_fake, llm_settings
from fake_model import fake_reply

GAME = "kitchen"
TIMEOUT_SECONDS = guard.MODEL_TIMEOUT_SECONDS * 2
PRACTICE_PREFIX = "Thought: I now know the final answer\nFinal Answer: "


class PracticeLLM(BaseLLM):
    def __init__(self):
        super().__init__(model="fake", temperature=0)

    def call(self, messages, *args, **kwargs):
        return PRACTICE_PREFIX + fake_reply(GAME)

    def supports_function_calling(self):
        return False

    def supports_stop_words(self):
        return False

    def get_context_window_size(self):
        return 8192


def model_name():
    return llm_settings()["LLM_MODEL"]


def get_llm():
    if is_fake():
        return PracticeLLM()
    settings = llm_settings()
    options = {"model": f"{settings['LLM_PROVIDER']}/{settings['LLM_MODEL']}", "timeout": TIMEOUT_SECONDS}
    if settings["LLM_API_KEY"]:
        options["api_key"] = settings["LLM_API_KEY"]
    if settings["LLM_BASE_URL"]:
        options["base_url"] = settings["LLM_BASE_URL"]
    return LLM(**options)
