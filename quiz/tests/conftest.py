import json
import os

os.environ["LOG_TO_FILE"] = "0"  # tests read log lines from memory, never from the real logs folder

import pytest

os.environ["LLM_PROVIDER"] = "fake"
os.environ["LLM_MODEL"] = "fake"
os.environ["INTERNAL_SECRET"] = "test-internal-secret-for-the-quiz-tests-0123456789"


@pytest.fixture(autouse=True)
def fresh_calls():
    import recorder

    recorder.CALLS.clear()
    yield


def request_text(llm_request):
    parts = [str(getattr(llm_request.config, "system_instruction", "") or "")]
    for content in llm_request.contents or []:
        for part in content.parts or []:
            if part.text:
                parts.append(part.text)
    return "\n".join(parts)


@pytest.fixture
def model_inputs(monkeypatch):
    import llm

    seen = []
    original = llm.PracticeLlm.generate_content_async

    async def spy(self, llm_request, stream=False):
        seen.append(request_text(llm_request))
        async for response in original(self, llm_request, stream):
            yield response

    monkeypatch.setattr(llm.PracticeLlm, "generate_content_async", spy)
    return seen


@pytest.fixture
def practice_answer(monkeypatch):
    import fake_model

    def change(**fields):
        answer = json.loads(fake_model.FAKE_ANSWERS["quiz"])
        answer.update(fields)
        monkeypatch.setitem(fake_model.FAKE_ANSWERS, "quiz", json.dumps(answer))

    return change
