"""Stage 11: the gateway's logs follow one click, record every refusal and never hold a secret."""
import json
import logging
import os

import httpx
import pytest

import config
import logs
import proxy
import security
from test_gateway import PASSWORD, FakeServices, arcade, services  # noqa: F401  (pytest fixtures)

WRONG_PASSWORD = "Wrong-Password-Guess-99"


@pytest.fixture
def lines(caplog):
    caplog.set_level(logging.INFO, logger="arcade.events")

    def read():
        return [json.loads(record.getMessage()) for record in caplog.records if record.name == "arcade.events"]

    return read


@pytest.fixture
def seen_ids(monkeypatch, services):  # noqa: F811
    ids = []
    original = services.handler

    def handler(request):
        ids.append(request.headers.get("x-request-id"))
        return original(request)

    monkeypatch.setattr(proxy, "TRANSPORT", httpx.MockTransport(handler))
    return ids


def test_one_click_keeps_one_request_id_from_gateway_to_game(arcade, seen_ids, lines):  # noqa: F811
    client = arcade("tracer")
    response = client.post("/games/mystery/games")
    request_id = response.headers["X-Request-ID"]
    assert logs.valid_request_id(request_id)
    assert seen_ids[-1] == request_id, "the game must receive the same request ID"
    mine = [line for line in lines() if line["request_id"] == request_id]
    request_line = next(line for line in mine if line["event"] == "request")
    assert request_line["player_id"] == client.game_id
    assert request_line["status"] == 201 and request_line["path"] == "/games/mystery/games"
    assert isinstance(request_line["latency_ms"], int)
    assert {"time", "service", "level", "event", "request_id", "player_id"} <= set(request_line)


def test_a_valid_incoming_request_id_is_reused_and_a_bad_one_is_replaced(arcade, lines):  # noqa: F811
    client = arcade("ids")
    kept = client.get("/me", headers={"X-Request-ID": "req_0123456789ab"})
    assert kept.headers["X-Request-ID"] == "req_0123456789ab"
    replaced = client.get("/me", headers={"X-Request-ID": "req_1\n{\"event\": \"forged\"}"})
    assert replaced.headers["X-Request-ID"] != "req_0123456789ab"
    assert logs.valid_request_id(replaced.headers["X-Request-ID"])
    assert not any(line["event"] == "forged" for line in lines())


def test_refusals_are_logged(arcade, services, lines, monkeypatch):  # noqa: F811
    client = arcade("refuser")
    client.post("/auth/login", json={"email": client.email, "password": WRONG_PASSWORD})
    client.post("/games/mystery/not-a-real-path")
    client.post("/games/mystery/games", content=b"{not json")
    monkeypatch.setitem(config.LIMITS, "leaderboard", (1, 60))
    client.get("/leaderboard/quiz")
    client.get("/leaderboard/quiz")
    client.cookies.clear()
    client.get("/me")
    events = [line["event"] for line in lines()]
    for expected in ["login_failed", "path_refused", "rejected_input", "rate_limited", "not_signed_in"]:
        assert expected in events, f"{expected} was not logged"
    rate = next(line for line in lines() if line["event"] == "rate_limited")
    assert rate["rule"] == "leaderboard" and rate["level"] == "WARNING"


def test_a_finished_game_is_logged_once(arcade, services, lines):  # noqa: F811
    client = arcade("winner")
    game_id = client.post("/games/mystery/games").json()["id"]
    client.post(f"/games/mystery/games/{game_id}/confirm", json={"confirmed": True})
    client.get(f"/games/mystery/games/{game_id}")
    recorded = [line for line in lines() if line["event"] == "result_recorded"]
    assert len(recorded) == 1, "viewing a finished game again must not log a second result"
    assert recorded[0]["game"] == "mystery" and recorded[0]["outcome"] == "won"
    assert recorded[0]["player_id"] == client.game_id


def test_no_password_token_key_or_email_is_ever_logged(arcade, services, lines):  # noqa: F811
    client = arcade("secretkeeper")
    client.post("/auth/login", json={"email": client.email, "password": WRONG_PASSWORD})
    client.post("/auth/login", json={"email": client.email, "password": PASSWORD})
    client.post("/auth/reset", json={"token": "made-up-reset-token-123456", "password": PASSWORD,
                                     "password_again": PASSWORD})
    game_id = client.post("/games/mystery/games").json()["id"]
    with client.stream("POST", f"/games/mystery/games/{game_id}/ask",
                       json={"suspect": "s1", "question": "Where were you?"}) as response:
        list(response.iter_lines())
    client.post("/auth/refresh")
    cookies = [value for value in client.cookies.values() if value]
    assert cookies, "the test must have real cookie values to look for"
    text = "\n".join(json.dumps(line) for line in lines())
    forbidden = [PASSWORD, WRONG_PASSWORD, client.email, "made-up-reset-token-123456", security.JWT_SECRET,
                 proxy.INTERNAL_SECRET, *cookies]
    if os.environ.get("LLM_API_KEY"):
        forbidden.append(os.environ["LLM_API_KEY"])
    for secret in forbidden:
        assert secret not in text, "a secret reached the gateway log"
    for line in lines():
        assert not any("password" in name or name == "email" for name in line), line
