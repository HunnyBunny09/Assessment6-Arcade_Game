import os

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.genai import types

import guard
from arcade import is_fake, llm_settings, setting
from fake_model import fake_reply

GAME = "quiz"
GOOGLE_PROVIDERS = {"google", "gemini", "google_genai"}


class PracticeLlm(BaseLlm):
    model: str = "fake"

    async def generate_content_async(self, llm_request, stream=False):
        yield LlmResponse(content=types.Content(role="model", parts=[types.Part(text=fake_reply(GAME))]))


def model_name():
    return llm_settings()["LLM_MODEL"]


def get_model():
    if is_fake():
        return PracticeLlm()
    settings = llm_settings()
    provider = settings["LLM_PROVIDER"].lower()
    if provider in GOOGLE_PROVIDERS:
        if settings["LLM_API_KEY"]:
            os.environ["GOOGLE_API_KEY"] = settings["LLM_API_KEY"]
        return settings["LLM_MODEL"]
    import litellm
    from google.adk.models.lite_llm import LiteLlm

    litellm.drop_params = True
    options = {"model": f"{provider}/{settings['LLM_MODEL']}", "timeout": guard.MODEL_TIMEOUT_SECONDS,
               "reasoning_effort": setting("LLM_REASONING_EFFORT", "none")}
    if settings["LLM_API_KEY"]:
        options["api_key"] = settings["LLM_API_KEY"]
    if settings["LLM_BASE_URL"]:
        options["api_base"] = settings["LLM_BASE_URL"]
    return LiteLlm(**options)
