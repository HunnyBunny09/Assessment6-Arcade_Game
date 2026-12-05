import os
import time

import pytest
from fastapi.testclient import TestClient

import config
import db as database
import results
from main import app

pytestmark = pytest.mark.skipif(os.environ.get("ARCADE_LIVE") != "1",
                                reason="Set ARCADE_LIVE=1 with all three game services running")
PASSWORD = "Blue-Kettle-Sunrise-42"


@pytest.fixture
def player(fresh_redis, monkeypatch):
    database.Base.metadata.drop_all(database.engine)
    database.Base.metadata.create_all(database.engine)
    results.CACHE.clear()
    monkeypatch.setitem(config.LIMITS, "register", (1000, 3600))
    with TestClient(app, base_url="https://testserver") as client:
        body = {"email": "live@arcadeplayer.com", "username": "live_player", "password": PASSWORD,
                "password_again": PASSWORD}
        assert client.post("/auth/register", json=body).status_code == 201
        assert client.post("/auth/login", json={"email": body["email"], "password": PASSWORD}).status_code == 200
        yield client


def test_all_three_services_are_running(player):
    assert player.get("/health/games").json() == {"mystery": "running", "kitchen": "running", "quiz": "running"}


def test_mystery_through_the_gateway(player):
    game = player.post("/games/mystery/games", json={}).json()
    game_id = game["id"]
    with player.stream("POST", f"/games/mystery/games/{game_id}/ask",
                       json={"suspect": "s3", "question": "What did you hear?"}) as reply:
        assert reply.status_code == 200
        assert any('"done"' in line for line in reply.iter_lines())
    assert player.post(f"/games/mystery/games/{game_id}/search", json={"room": "r1"}).json()["clues"]
    waiting = player.post(f"/games/mystery/games/{game_id}/accuse", json={"suspect": "s1", "weapon": "w1"}).json()
    assert waiting["confirm"]["question"] == "Are you sure?"
    final = player.post(f"/games/mystery/games/{game_id}/confirm", json={"confirmed": True}).json()
    assert final["status"] in {"won", "lost"}
    assert player.get("/leaderboard/mystery").json()["you"]["username"] == "live_player"


def test_kitchen_through_the_gateway(player):
    order = player.post("/games/kitchen/orders",
                        json={"ingredients": ["rice", "eggs", "spinach"], "allergies": [], "servings": 2}).json()
    for _ in range(120):
        order = player.get(f"/games/kitchen/orders/{order['id']}").json()
        if order["finished"]:
            break
        time.sleep(0.5)
    assert order["status"] == "served"
    assert player.get("/leaderboard/kitchen").json()["you"]["total_score"] >= 7


def test_quiz_through_the_gateway(player):
    game = player.post("/games/quiz/games", json={"topic": "Space"}).json()
    for round_number in range(1, game["rounds"] + 1):
        view = player.post(f"/games/quiz/games/{game['id']}/answer", json={"choice": 1}).json()
        if round_number < game["rounds"]:
            player.post(f"/games/quiz/games/{game['id']}/next")
    assert view["finished"] is True
    assert player.get("/leaderboard/quiz").json()["you"]["games_finished"] == 1
