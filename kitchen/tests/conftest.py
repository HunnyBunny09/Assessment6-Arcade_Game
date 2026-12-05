import json
import os

os.environ["LOG_TO_FILE"] = "0"  # tests read log lines from memory, never from the real logs folder

import pytest

os.environ["LLM_PROVIDER"] = "fake"
os.environ["LLM_MODEL"] = "fake"
os.environ["INTERNAL_SECRET"] = "test-internal-secret-for-the-kitchen-tests-0123456789"
for name in ("CREWAI_DISABLE_TELEMETRY", "CREWAI_DISABLE_TRACKING", "OTEL_SDK_DISABLED"):
    os.environ[name] = "true"
os.environ["CREWAI_TRACING_ENABLED"] = "false"


@pytest.fixture(autouse=True)
def clean_kitchen():
    import jobs
    import recorder

    recorder.CALLS.clear()
    jobs.JOBS.clear()
    jobs.ACTIVE.clear()
    yield


@pytest.fixture
def practice_answer(monkeypatch):
    import fake_model

    def change(**fields):
        answer = json.loads(fake_model.FAKE_ANSWERS["kitchen"])
        answer.update(fields)
        monkeypatch.setitem(fake_model.FAKE_ANSWERS, "kitchen", json.dumps(answer))

    return change


@pytest.fixture
def model_messages(monkeypatch):
    import llm

    seen = []
    original = llm.PracticeLLM.call

    def spy(self, messages, *args, **kwargs):
        seen.append(messages if isinstance(messages, str) else json.dumps(messages, default=str))
        return original(self, messages, *args, **kwargs)

    monkeypatch.setattr(llm.PracticeLLM, "call", spy)
    return seen
