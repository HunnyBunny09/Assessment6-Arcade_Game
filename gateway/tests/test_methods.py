"""The gateway knows which HTTP method each game path accepts, and the docs show one entry per method."""
import json
import logging

import pytest

import proxy
from main import app
from test_gateway import arcade, services  # noqa: F401  (pytest fixtures)

GAME_ID = "a" * 32
WRONG_METHOD = [
    ("get", "/games/mystery/games", "POST"),
    ("get", f"/games/mystery/games/{GAME_ID}/ask", "POST"),
    ("get", f"/games/mystery/games/{GAME_ID}/accuse", "POST"),
    ("get", "/games/kitchen/orders", "POST"),
    ("get", f"/games/quiz/games/{GAME_ID}/answer", "POST"),
    ("get", f"/games/quiz/games/{GAME_ID}/next", "POST"),
    ("post", f"/games/mystery/games/{GAME_ID}", "GET"),
    ("post", f"/games/kitchen/orders/{GAME_ID}", "GET"),
    ("post", f"/games/quiz/games/{GAME_ID}", "GET"),
]


@pytest.mark.parametrize("method,path,accepted", WRONG_METHOD)
def test_the_wrong_method_is_refused_at_the_gateway_and_never_reaches_a_game(arcade, services, method, path, accepted):  # noqa: F811
    client = arcade("method_user")
    response = getattr(client, method)(path)
    assert response.status_code == 405
    assert response.headers["Allow"] == accepted
    assert response.json() == {"code": "method_not_allowed", "message": "That action is not allowed here."}
    assert services.seen == [], "a refused method must not be forwarded"


def test_the_right_methods_still_work(arcade, services):  # noqa: F811
    client = arcade("right_methods")
    game_id = client.post("/games/mystery/games").json()["id"]
    assert client.get(f"/games/mystery/games/{game_id}").status_code == 200
    assert client.post("/games/kitchen/orders", json={"ingredients": ["rice"]}).status_code == 202


def test_unknown_paths_are_still_404_for_any_method(arcade, services):  # noqa: F811
    client = arcade("unknown_paths")
    assert client.get("/games/mystery/secret").status_code == 404
    assert client.post("/games/mystery/secret").status_code == 404
    assert client.get("/games/nowhere/games").status_code == 404
    assert services.seen == []


def test_signed_out_callers_get_401_before_any_405(arcade, services):  # noqa: F811
    from fastapi.testclient import TestClient

    with TestClient(app, base_url="https://testserver") as stranger:
        assert stranger.get("/games/mystery/games").status_code == 401
        assert stranger.post(f"/games/mystery/games/{GAME_ID}").status_code == 401


def test_a_refused_method_is_logged(arcade, services, caplog):  # noqa: F811
    caplog.set_level(logging.INFO, logger="arcade.events")
    arcade("method_logger").get("/games/mystery/games")
    lines = [json.loads(r.getMessage()) for r in caplog.records if r.name == "arcade.events"]
    refused = [line for line in lines if line["event"] == "method_refused"]
    assert refused and refused[0]["method"] == "GET" and refused[0]["level"] == "WARNING"


def test_every_method_gets_its_own_entry_in_the_docs():
    operations = app.openapi()["paths"]["/games/{game}/{path}"]
    assert set(operations) == {"get", "post"}
    assert operations["get"]["operationId"] != operations["post"]["operationId"]


def test_every_allowed_path_has_exactly_one_known_method():
    for game, table in proxy.ALLOWED_PATHS.items():
        assert table, game
        assert set(table.values()) <= {"GET", "POST"}
    for game, table in proxy.STREAMED_PATHS.items():
        for path, method in table.items():
            assert proxy.ALLOWED_PATHS[game][path] == method
