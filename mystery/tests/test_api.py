import json
import os

import pytest
from fastapi.testclient import TestClient

import main

SECRET = os.environ["INTERNAL_SECRET"]


def headers(player="player-1", secret=SECRET):
    return {"x-internal-secret": secret, "x-player-id": player}


@pytest.fixture
def client(store):
    main.app.dependency_overrides[main.get_store] = lambda: store
    with TestClient(main.app) as test_client:
        yield test_client
    main.app.dependency_overrides.clear()


def new_game(client, player="player-1"):
    response = client.post("/games", headers=headers(player))
    assert response.status_code == 201
    return response.json()["id"]


def stream_lines(client, url, body, player="player-1"):
    with client.stream("POST", url, json=body, headers=headers(player)) as response:
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("application/x-ndjson")
        return [json.loads(line) for line in response.iter_lines() if line]


def test_health(client):
    assert client.get("/health").json() == {"status": "ok", "game": "mystery"}


def test_calls_without_the_gateway_secret_are_refused(client):
    assert client.post("/games").status_code == 403
    assert client.post("/games", headers=headers(secret="wrong")).status_code == 403
    assert client.post("/games", headers={"x-internal-secret": SECRET}).status_code == 403


def test_create_and_read_a_game(client):
    game_id = new_game(client)
    response = client.get(f"/games/{game_id}", headers=headers())
    assert response.status_code == 200
    assert response.json()["status"] == "playing"
    assert response.headers["Cache-Control"] == "no-store"


def test_badly_formed_game_id_is_refused(client):
    assert client.get("/games/not-a-game", headers=headers()).status_code == 422


def test_another_players_game_is_not_found(client):
    game_id = new_game(client)
    assert client.get(f"/games/{game_id}", headers=headers("player-2")).status_code == 404
    response = client.post(f"/games/{game_id}/search", json={"room": "r1"}, headers=headers("player-2"))
    assert response.status_code == 404


def test_suspect_reply_streams_word_by_word(client):
    game_id = new_game(client)
    lines = stream_lines(client, f"/games/{game_id}/ask", {"suspect": "s3", "question": "What did you hear?"})
    assert sum(1 for line in lines if line["type"] == "token") > 1
    assert lines[-1]["type"] == "done"
    assert lines[-1]["game"]["questions_used"] == 1


def test_compare_streams_too(client):
    game_id = new_game(client)
    lines = stream_lines(client, f"/games/{game_id}/compare",
                         {"suspects": ["s1", "s4"], "question": "Where were you at eleven?"})
    assert lines[-1]["game"]["questions_used"] == 2


def test_bad_question_gets_an_error_before_streaming(client):
    game_id = new_game(client)
    response = client.post(f"/games/{game_id}/ask", json={"suspect": "s1", "question": "x" * 201}, headers=headers())
    assert response.status_code == 400
    assert response.json()["code"] == "bad_move"
    response = client.post(f"/games/{game_id}/ask", json={"suspect": "s9", "question": "Hello?"}, headers=headers())
    assert response.status_code == 400


def test_search_and_files_routes(client):
    game_id = new_game(client)
    game = client.post(f"/games/{game_id}/search", json={"room": "r2"}, headers=headers()).json()
    assert [c["id"] for c in game["clues"]] == ["c3"]
    game = client.post(f"/games/{game_id}/files", json={"question": "Was there poison in the blood?"},
                       headers=headers()).json()
    assert "medical_report.md" in game["history"][-1]["text"]


def test_accuse_confirm_and_finish(client):
    game_id = new_game(client)
    waiting = client.post(f"/games/{game_id}/accuse", json={"suspect": "s4", "weapon": "w4"}, headers=headers())
    assert waiting.json()["confirm"]["question"] == "Are you sure?"
    cancelled = client.post(f"/games/{game_id}/confirm", json={"confirmed": False}, headers=headers()).json()
    assert cancelled["status"] == "playing" and cancelled["confirm"] is None
    client.post(f"/games/{game_id}/accuse", json={"suspect": "s4", "weapon": "w4"}, headers=headers())
    finished = client.post(f"/games/{game_id}/confirm", json={"confirmed": True}, headers=headers()).json()
    assert finished["status"] == "lost"
    again = client.post(f"/games/{game_id}/search", json={"room": "r1"}, headers=headers())
    assert again.status_code == 409


def test_no_response_reveals_the_answer(client):
    game_id = new_game(client)
    texts = [client.get(f"/games/{game_id}", headers=headers()).text]
    for room in ["r1", "r2", "r3", "r4"]:
        texts.append(client.post(f"/games/{game_id}/search", json={"room": room}, headers=headers()).text)
    texts.append(client.post(f"/games/{game_id}/accuse", json={"suspect": "s1", "weapon": "w1"}, headers=headers()).text)
    texts.append(client.post(f"/games/{game_id}/confirm", json={"confirmed": True}, headers=headers()).text)
    for text in texts:
        for word in ["killer", "solution", "culprit", "murderer"]:
            assert word not in text.lower()
