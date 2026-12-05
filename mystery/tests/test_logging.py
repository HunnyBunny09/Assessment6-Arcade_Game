"""Stage 11: Midnight Mansion logs follow the gateway's request ID and never hold the solution or a prompt."""
import json
import logging

import pytest

import graph
import logs
from test_api import SECRET, client, headers, new_game, stream_lines  # noqa: F401  (pytest fixture)

REQUEST_ID = "req_00000000aaaa"
PLAYER = "GA-LOGTEST1"


@pytest.fixture
def lines(caplog):
    caplog.set_level(logging.INFO, logger="arcade.events")
    return lambda: [json.loads(r.getMessage()) for r in caplog.records if r.name == "arcade.events"]


def traced(player=PLAYER, request_id=REQUEST_ID):
    return {**headers(player), "x-request-id": request_id}


def test_the_gateways_request_id_reaches_every_model_call(client, lines):  # noqa: F811
    game_id = client.post("/games", headers=traced()).json()["id"]
    with client.stream("POST", f"/games/{game_id}/ask", json={"suspect": "s1", "question": "Where were you?"},
                       headers=traced(request_id="req_00000000bbbb")) as response:
        assert response.headers["X-Request-ID"] == "req_00000000bbbb"
        list(response.iter_lines())
    calls = [line for line in lines() if line["event"] == "model_call"]
    assert calls, "a model call must be logged"
    for call in calls:
        assert call["request_id"] == "req_00000000bbbb" and call["player_id"] == PLAYER
        assert call["game"] == "mystery" and call["model"] == "fake"
        assert {"input_tokens", "output_tokens", "latency_ms", "cost_usd", "outcome", "step"} <= set(call)


def test_rejected_input_and_refused_calls_are_logged(client, lines):  # noqa: F811
    game_id = client.post("/games", headers=traced()).json()["id"]
    client.post(f"/games/{game_id}/files", json={"question": "   "}, headers=traced())
    client.post("/games", headers={"x-internal-secret": "wrong", "x-player-id": PLAYER})
    events = [line["event"] for line in lines()]
    assert "rejected_input" in events and "move_refused" in events and "not_from_gateway" in events


def test_the_solution_and_prompts_never_reach_the_logs(client, lines):  # noqa: F811
    game_id = client.post("/games", headers=traced()).json()["id"]
    with client.stream("POST", f"/games/{game_id}/ask", json={"suspect": "s2", "question": "Did you do it?"},
                       headers=traced()) as response:
        list(response.iter_lines())
    client.post(f"/games/{game_id}/accuse", json={"suspect": "s2", "weapon": "w2"}, headers=traced())
    finished = client.post(f"/games/{game_id}/confirm", json={"confirmed": True}, headers=traced()).json()
    assert finished["status"] == "won"
    text = "\n".join(json.dumps(line) for line in lines())
    verdict = next(line for line in lines() if line["event"] == "verdict")
    assert verdict["outcome"] == "won" and "suspect" not in verdict and "weapon" not in verdict
    for secret in ["Victor Hale", "Brass candlestick", "killer", graph.SPEECH_RULE, "Did you do it?", SECRET]:
        assert secret not in text, f"{secret[:30]!r} reached the log"
