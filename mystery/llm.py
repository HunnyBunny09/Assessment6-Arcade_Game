import time
from functools import lru_cache
from itertools import cycle

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

import guard
from arcade import is_fake, llm_settings
from fake_model import fake_reply
from recorder import record

GAME = "mystery"
TIMEOUT_SECONDS = guard.MODEL_TIMEOUT_SECONDS
MAX_RETRIES = 1


class ModelUnavailable(RuntimeError):
    pass


@lru_cache
def get_llm():
    if is_fake():
        return GenericFakeChatModel(messages=cycle([AIMessage(content=fake_reply(GAME))]))
    from langchain.chat_models import init_chat_model

    settings = llm_settings()
    options = {"model_provider": settings["LLM_PROVIDER"], "timeout": TIMEOUT_SECONDS, "max_retries": MAX_RETRIES}
    if settings["LLM_API_KEY"]:
        options["api_key"] = settings["LLM_API_KEY"]
    if settings["LLM_BASE_URL"]:
        options["base_url"] = settings["LLM_BASE_URL"]
    return init_chat_model(settings["LLM_MODEL"], **options)


def text_of(message):
    content = message.content
    if isinstance(content, str):
        return content
    return "".join(part.get("text", "") if isinstance(part, dict) else str(part) for part in content)


def ask(step, system, user):
    started = time.time()
    model_name = llm_settings()["LLM_MODEL"]
    try:
        reply = get_llm().invoke([SystemMessage(system), HumanMessage(user)])
    except Exception as error:
        record(GAME, step, started, 0, 0, model_name, outcome="error")
        raise ModelUnavailable("The model did not answer. Please try again.") from error
    usage = getattr(reply, "usage_metadata", None) or {}
    input_tokens = usage.get("input_tokens", 0)
    output_tokens = usage.get("output_tokens", 0)
    record(GAME, step, started, input_tokens, output_tokens, model_name)
    return text_of(reply).strip(), input_tokens + output_tokens
