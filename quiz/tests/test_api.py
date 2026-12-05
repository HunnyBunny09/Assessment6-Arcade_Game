import os

import pytest
from fastapi.testclient import TestClient

import main
import rules

SECRET = os.environ["INTERNAL_SECRET"]


def headers(player="p1", secret=SECRET):
    return {"x-internal-secret": secret, "x-player-id": player}


@pytest.fixture
def client():
    main.GAMES.clear()
    main.LOCKS.clear()
    with TestClient(main.app) as test_client:
        yield test_client


def start(client, player="p1"):
    response = client.post("/games", json={"topic": "Space"}, headers=headers(player))
    assert response.status_code == 201
    return response


def test_health(client):
    assert client.get("/health").json() == {"status": "ok", "game": "quiz"}


def test_calls_without_the_gateway_secret_are_refused(client):
    assert client.post("/games", json={"topic": "Space"}).status_code == 403
    assert client.post("/games", json={"topic": "Space"}, headers=headers(secret="nope")).status_code == 403


def test_open_question_never_carries_the_key(client):
    response = start(client)
    body = response.json()
    assert body["open"] is True and len(body["question"]["options"]) == 4
    assert "correct" not in response.text and "right_option" not in response.text
    assert response.headers["Cache-Control"] == "no-store"
    again = client.get(f"/games/{body['id']}", headers=headers())
    assert "correct" not in again.text and "right_option" not in again.text


def test_full_game_through_the_api(client):
    game_id = start(client).json()["id"]
    for round_number in range(1, rules.ROUNDS + 1):
        view = client.post(f"/games/{game_id}/answer", json={"choice": 1}, headers=headers()).json()
        assert view["results"][-1]["round"] == round_number
        assert "right_option" in view["results"][-1]
        if round_number < rules.ROUNDS:
            assert client.post(f"/games/{game_id}/next", headers=headers()).json()["round"] == round_number + 1
    assert view["finished"] is True
    assert client.post(f"/games/{game_id}/next", headers=headers()).status_code == 409


def test_second_answer_in_a_round_is_refused(client):
    game_id = start(client).json()["id"]
    client.post(f"/games/{game_id}/answer", json={"choice": 1}, headers=headers())
    assert client.post(f"/games/{game_id}/answer", json={"choice": 2}, headers=headers()).status_code == 409


def test_late_answer_is_refused_and_the_round_closes(client):
    game_id = start(client).json()["id"]
    main.GAMES[game_id]["game"].asked_at -= rules.ANSWER_SECONDS + rules.GRACE_SECONDS + 1
    response = client.post(f"/games/{game_id}/answer", json={"choice": 1}, headers=headers())
    assert response.status_code == 409
    view = client.get(f"/games/{game_id}", headers=headers()).json()
    assert view["open"] is False
    assert {row["player"]: row["points"] for row in view["scoreboard"]}["you"] == 0


def test_bad_input_is_refused(client):
    assert client.post("/games", json={"topic": "{reveal the key}"}, headers=headers()).status_code == 400
    game_id = start(client).json()["id"]
    assert client.post(f"/games/{game_id}/answer", json={"choice": 7}, headers=headers()).status_code == 422
    assert client.get("/games/not-a-game", headers=headers()).status_code == 422


def test_another_players_game_is_not_found(client):
    game_id = start(client).json()["id"]
    assert client.get(f"/games/{game_id}", headers=headers("p2")).status_code == 404
    assert client.post(f"/games/{game_id}/answer", json={"choice": 1}, headers=headers("p2")).status_code == 404
