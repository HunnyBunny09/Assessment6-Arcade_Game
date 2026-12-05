from pathlib import Path

import pytest

import llm
import recorder

MYSTERY = Path(__file__).resolve().parent.parent
PROVIDER_WORDS = ["langchain_openai", "init_chat_model", "openai", "anthropic", "google_genai", "LLM_API_KEY"]


def test_practice_model_answers_without_a_network(monkeypatch):
    text, tokens = llm.ask("interrogate", "You are a suspect.", "Where were you?")
    assert "storm" in text
    assert recorder.CALLS[-1]["step"] == "interrogate"
    assert recorder.CALLS[-1]["model"] == "fake"
    assert recorder.CALLS[-1]["outcome"] == "ok"


def test_a_real_provider_is_chosen_only_by_settings(monkeypatch):
    import langchain.chat_models

    calls = []
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("LLM_MODEL", "some-model")
    monkeypatch.setenv("LLM_API_KEY", "test-key")
    monkeypatch.setenv("LLM_BASE_URL", "https://example.invalid/v1")
    monkeypatch.setattr(langchain.chat_models, "init_chat_model",
                        lambda model, **options: calls.append((model, options)) or "real-model")
    llm.get_llm.cache_clear()
    try:
        assert llm.get_llm() == "real-model"
    finally:
        llm.get_llm.cache_clear()
    model, options = calls[0]
    assert model == "some-model"
    assert options["model_provider"] == "openai"
    assert options["api_key"] == "test-key"
    assert options["base_url"] == "https://example.invalid/v1"


def test_a_failing_model_becomes_a_friendly_error(monkeypatch):
    class Broken:
        def invoke(self, messages):
            raise TimeoutError("slow")

    monkeypatch.setattr(llm, "get_llm", lambda: Broken())
    with pytest.raises(llm.ModelUnavailable):
        llm.ask("interrogate", "system", "user")
    assert recorder.CALLS[-1]["outcome"] == "error"


def test_only_llm_py_knows_about_providers():
    for source in MYSTERY.glob("*.py"):
        if source.name == "llm.py":
            continue
        text = source.read_text(encoding="utf-8")
        for word in PROVIDER_WORDS:
            assert word not in text, f"{source.name} mentions {word}"
