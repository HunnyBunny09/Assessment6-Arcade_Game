"""Stage 11: Quiz Showdown logs every model call with the request ID and never the answer key."""
import json
import logging

import pytest

import engine
from test_api import SECRET, client, headers  # noqa: F401  (pytest fixture)

PLAYER = "GA-LOGTEST3"


@pytest.fixture
def lines(caplog):
    caplog.set_level(logging.INFO, logger="arcade.events")
    return lambda: [json.loads(r.getMessage()) for r in caplog.records if r.name == "arcade.events"]


def traced(request_id):
    return {**headers(PLAYER), "x-request-id": request_id}


def test_model_calls_carry_the_request_id_and_the_key_never_appears(client, lines):  # noqa: F811
    started = client.post("/games", json={"topic": "Space"}, headers=traced("req_000000001111"))
    game_id = started.json()["id"]
    writer = [line for line in lines() if line["event"] == "model_call" and line["step"] == "write_question"]
    assert writer and all(line["request_id"] == "req_000000001111" and line["player_id"] == PLAYER
                          for line in writer)
    result = client.post(f"/games/{game_id}/answer", json={"choice": 1}, headers=traced("req_000000002222")).json()
    panel = [line for line in lines() if line["event"] == "model_call" and line["step"] == "panel"]
    assert panel and panel[-1]["request_id"] == "req_000000002222"
    assert any(line["event"].startswith("round_") for line in lines())
    text = "\n".join(json.dumps(line) for line in lines())
    question = result["results"][-1]["question"] if result.get("results") else "Red Planet"
    for secret in ["right_option", "correct", question, SECRET]:
        assert secret not in text, f"{secret[:30]!r} reached the log"


def test_a_blocked_key_leak_is_logged(client, lines, monkeypatch):  # noqa: F811
    game_id = client.post("/games", json={"topic": "Space"}, headers=traced("req_000000003333")).json()["id"]
    monkeypatch.setattr(engine, "KEY_MARKERS", ["option 0"])  # every card now "leaks": the round must be skipped
    client.post(f"/games/{game_id}/answer", json={"choice": 1}, headers=traced("req_000000004444"))
    events = [line["event"] for line in lines()]
    assert "safety_check_failed" in events and "key_leak_blocked" in events and "round_skipped" in events


def test_rejected_topic_is_logged(client, lines):  # noqa: F811
    client.post("/games", json={"topic": " "}, headers=traced("req_000000005555"))
    refused = [line for line in lines() if line["event"] == "move_refused"]
    assert refused and refused[0]["request_id"] == "req_000000005555"
