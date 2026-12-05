import os

os.environ["LOG_TO_FILE"] = "0"  # tests read log lines from memory, never from the real logs folder

import pytest

os.environ["LLM_PROVIDER"] = "fake"
os.environ["LLM_MODEL"] = "fake"
os.environ["INTERNAL_SECRET"] = "test-internal-secret-for-the-mystery-tests-0123456789"


@pytest.fixture(autouse=True)
def fresh_calls():
    import recorder

    recorder.CALLS.clear()
    yield


@pytest.fixture
def store(tmp_path):
    import games

    saved = games.Games(tmp_path / "saves.sqlite")
    yield saved
    saved.close()


@pytest.fixture
def prompts(monkeypatch):
    import llm

    seen = []
    original = llm.ask

    def spy(step, system, user):
        seen.append({"step": step, "system": system, "user": user})
        return original(step, system, user)

    monkeypatch.setattr(llm, "ask", spy)
    return seen
