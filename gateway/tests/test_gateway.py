import json
import re
import uuid

import httpx
import pytest
from fastapi.testclient import TestClient

import config
import db as database
import proxy
import results
import security
from main import app

PASSWORD = "Blue-Kettle-Sunrise-42"
HEX = re.compile(r"[0-9a-f]{32}")


class FakeServices:
    def __init__(self):
        self.secret = proxy.INTERNAL_SECRET
        self.seen = []
        self.down = set()
        self.slow = set()
        self.broken = set()
        self.games = {}

    def handler(self, request):
        game = {8301: "mystery", 8302: "kitchen", 8303: "quiz"}[request.url.port]
        if game in self.down:
            raise httpx.ConnectError("down", request=request)
        if game in self.slow:
            raise httpx.ReadTimeout("slow", request=request)
        path = request.url.path
        if path == "/health":
            return httpx.Response(200, json={"status": "ok"})
        if request.headers.get("x-internal-secret") != self.secret:
            return httpx.Response(403, json={"code": "forbidden", "message": "Only the gateway may call this."})
        player = request.headers.get("x-player-id")
        body = json.loads(request.content) if request.content else None
        self.seen.append({"game": game, "path": path, "player": player, "body": body,
                          "method": request.method})
        if game in self.broken:
            return httpx.Response(500, text="Traceback (most recent call last): secret internals")
        return getattr(self, game)(request.method, path, player, body)

    def owned(self, game_id, player):
        return self.games.get(game_id, {}).get("player") == player

    def mystery(self, method, path, player, body):
        if path == "/games" and method == "POST":
            game_id = uuid.uuid4().hex
            self.games[game_id] = {"player": player, "status": "playing", "questions_used": 3}
            return httpx.Response(201, json={"id": game_id, "status": "playing", "questions_used": 0})
        game_id = path.split("/")[2]
        if not self.owned(game_id, player):
            return httpx.Response(404, json={"code": "not_found", "message": "No such game."})
        game = self.games[game_id]
        if path.endswith("/ask"):
            lines = [{"type": "token", "text": "I "}, {"type": "token", "text": "was out."},
                     {"type": "done", "game": {"id": game_id, "status": "playing"}}]
            return httpx.Response(200, text="".join(json.dumps(line) + "\n" for line in lines),
                                  headers={"content-type": "application/x-ndjson"})
        if path.endswith("/confirm"):
            if game["status"] != "playing":
                return httpx.Response(409, json={"code": "not_allowed_now", "message": "This case is closed."})
            game["status"] = "won"
        return httpx.Response(200, json={"id": game_id, "status": game["status"],
                                         "questions_used": game["questions_used"]})

    def kitchen(self, method, path, player, body):
        if path == "/orders":
            job_id = uuid.uuid4().hex
            self.games[job_id] = {"player": player, "status": "served" if body["ingredients"] != ["rock"] else "refused"}
            return httpx.Response(202, json={"id": job_id, "status": "running", "finished": False})
        job_id = path.split("/")[2]
        if not self.owned(job_id, player):
            return httpx.Response(404, json={"code": "not_found", "message": "No such order."})
        status = self.games[job_id]["status"]
        dish = {"score": 8} if status == "served" else None
        return httpx.Response(200, json={"id": job_id, "status": status, "finished": True, "redos": 1, "dish": dish})

    def quiz(self, method, path, player, body):
        if path == "/games":
            game_id = uuid.uuid4().hex
            self.games[game_id] = {"player": player}
            return httpx.Response(201, json={"id": game_id, "finished": False, "scoreboard": []})
        game_id = path.split("/")[2]
        if not self.owned(game_id, player):
            return httpx.Response(404, json={"code": "not_found", "message": "No such game."})
        return httpx.Response(200, json={"id": game_id, "finished": True,
                                         "scoreboard": [{"player": "you", "points": 30},
                                                        {"player": "rookie", "points": 10}]})


@pytest.fixture
def services(monkeypatch):
    fake = FakeServices()
    monkeypatch.setattr(proxy, "TRANSPORT", httpx.MockTransport(fake.handler))
    return fake


@pytest.fixture
def arcade(fresh_redis, monkeypatch):
    database.Base.metadata.drop_all(database.engine)
    database.Base.metadata.create_all(database.engine)
    results.CACHE.clear()
    monkeypatch.setitem(config.LIMITS, "register", (1000, 3600))
    clients = []

    def player(name):
        client = TestClient(app, base_url="https://testserver")
        client.__enter__()
        clients.append(client)
        email = f"{name}@arcadeplayer.com"
        assert client.post("/auth/register", json={"email": email, "username": name, "password": PASSWORD,
                                                   "password_again": PASSWORD}).status_code == 201
        assert client.post("/auth/login", json={"email": email, "password": PASSWORD}).status_code == 200
        client.game_id = client.get("/me").json()["game_id"]
        client.email = email
        return client

    yield player
    for client in clients:
        client.__exit__(None, None, None)


def win_mystery(client):
    game_id = client.post("/games/mystery/games", json={}).json()["id"]
    reply = client.post(f"/games/mystery/games/{game_id}/confirm", json={"confirmed": True})
    assert reply.json()["status"] == "won"
    return game_id


def finish_kitchen(client, ingredients=("rice",)):
    job_id = client.post("/games/kitchen/orders", json={"ingredients": list(ingredients)}).json()["id"]
    return job_id, client.get(f"/games/kitchen/orders/{job_id}").json()


def finish_quiz(client):
    game_id = client.post("/games/quiz/games", json={"topic": "Space"}).json()["id"]
    return game_id, client.get(f"/games/quiz/games/{game_id}").json()


def rows(db_query):
    with database.SessionLocal() as session:
        return session.execute(db_query).all()


def all_results():
    from sqlalchemy import select

    return rows(select(results.Result.game, results.Result.outcome, results.Result.points, results.Result.effort))


def test_forwarding_adds_the_secret_and_the_players_game_id(arcade, services):
    ali = arcade("ali_01")
    reply = ali.post("/games/mystery/games", json={}, headers={"x-player-id": "someone-else",
                                                               "x-internal-secret": "guess"})
    assert reply.status_code == 201
    call = services.seen[-1]
    assert call["player"] == ali.game_id
    assert call["path"] == "/games"


def test_signed_out_calls_never_reach_a_game(arcade, services):
    with TestClient(app, base_url="https://testserver") as stranger:
        assert stranger.post("/games/mystery/games", json={}).status_code == 401
        assert stranger.get("/leaderboard/quiz").status_code == 401
    assert services.seen == []


@pytest.mark.parametrize("path", ["/games/mystery/admin", "/games/kitchen/results", "/games/quiz/games/x/answer",
                                  "/games/casino/games", "/games/mystery/games/" + "a" * 32 + "/judge"])
def test_paths_not_on_the_allowed_list_are_not_found(arcade, services, path):
    ali = arcade("ali_01")
    assert ali.post(path, json={}).status_code == 404
    assert services.seen == []


def test_streamed_suspect_reply_passes_through(arcade, services):
    ali = arcade("ali_01")
    game_id = ali.post("/games/mystery/games", json={}).json()["id"]
    with ali.stream("POST", f"/games/mystery/games/{game_id}/ask", json={"suspect": "s1", "question": "Hi?"}) as reply:
        assert reply.status_code == 200
        lines = [json.loads(line) for line in reply.iter_lines() if line]
    assert [line["type"] for line in lines] == ["token", "token", "done"]


def test_a_stopped_game_does_not_break_the_others(arcade, services):
    ali = arcade("ali_01")
    services.down.add("mystery")
    down = ali.post("/games/mystery/games", json={})
    assert down.status_code == 503
    assert down.json() == {"code": "game_unavailable", "message": "This game is not running right now. Please try again later."}
    assert ali.post("/games/quiz/games", json={"topic": "Space"}).status_code == 201
    assert ali.get("/me").status_code == 200
    assert ali.get("/health/games").json() == {"mystery": "not running", "kitchen": "running", "quiz": "running"}


def test_slow_game_gets_a_timeout_message(arcade, services):
    ali = arcade("ali_01")
    services.slow.add("kitchen")
    reply = ali.post("/games/kitchen/orders", json={"ingredients": ["rice"]})
    assert reply.status_code == 504 and reply.json()["code"] == "game_timeout"


def test_game_crash_details_are_never_shown(arcade, services):
    ali = arcade("ali_01")
    services.broken.add("quiz")
    reply = ali.post("/games/quiz/games", json={"topic": "Space"})
    assert reply.status_code == 502
    assert "Traceback" not in reply.text and "internals" not in reply.text


def test_game_refusals_keep_their_message(arcade, services):
    ali = arcade("ali_01")
    game_id = win_mystery(ali)
    again = ali.post(f"/games/mystery/games/{game_id}/confirm", json={"confirmed": True})
    assert again.status_code == 409 and again.json()["message"] == "This case is closed."


def test_wrong_internal_secret_is_treated_as_a_gateway_fault(arcade, services, monkeypatch):
    ali = arcade("ali_01")
    monkeypatch.setattr(proxy, "INTERNAL_SECRET", "wrong-secret")
    assert ali.post("/games/mystery/games", json={}).status_code == 502


def test_success_status_codes_pass_through(arcade, services):
    ali = arcade("ali_01")
    assert ali.post("/games/kitchen/orders", json={"ingredients": ["rice"]}).status_code == 202
    assert ali.post("/games/quiz/games", json={"topic": "Space"}).status_code == 201


def test_another_players_game_is_out_of_reach(arcade, services):
    ali, sam = arcade("ali_01"), arcade("sam_02")
    game_id = ali.post("/games/mystery/games", json={}).json()["id"]
    assert sam.get(f"/games/mystery/games/{game_id}").status_code == 404
    assert sam.post(f"/games/mystery/games/{game_id}/confirm", json={"confirmed": True}).status_code == 404
    assert all_results() == []


def test_finished_games_are_recorded_once(arcade, services):
    ali = arcade("ali_01")
    game_id = win_mystery(ali)
    for _ in range(3):
        ali.get(f"/games/mystery/games/{game_id}")
    job_id, order = finish_kitchen(ali)
    ali.get(f"/games/kitchen/orders/{job_id}")
    quiz_id, quiz = finish_quiz(ali)
    ali.get(f"/games/quiz/games/{quiz_id}")
    assert sorted(all_results()) == [("kitchen", "served", 8, 1), ("mystery", "won", 1, 3), ("quiz", "finished", 30, 1)]


def test_results_come_only_from_the_game_never_from_the_page(arcade, services):
    ali = arcade("ali_01")
    game_id = ali.post("/games/mystery/games", json={}).json()["id"]
    ali.post(f"/games/mystery/games/{game_id}/confirm",
             json={"confirmed": True, "status": "won", "points": 999, "questions_used": 0})
    assert all_results() == [("mystery", "won", 1, 3)]
    for attempt in [("post", "/leaderboard/quiz"), ("post", "/results"), ("post", "/games/quiz/results"),
                    ("post", "/games/quiz/games/" + "b" * 32 + "/score")]:
        method, path = attempt
        response = getattr(ali, method)(path, json={"game": "quiz", "points": 1000000})
        assert response.status_code in {404, 405}
    assert all_results() == [("mystery", "won", 1, 3)]


def test_three_boards_each_show_only_their_own_game(arcade, services):
    ali, sam, kim = arcade("ali_01"), arcade("sam_02"), arcade("kim_03")
    win_mystery(ali)
    finish_kitchen(sam)
    finish_quiz(kim)
    boards = {game: ali.get(f"/leaderboard/{game}").json() for game in results.GAMES}
    assert [row["username"] for row in boards["mystery"]["top"]] == ["ali_01"]
    assert [row["username"] for row in boards["kitchen"]["top"]] == ["sam_02"]
    assert [row["username"] for row in boards["quiz"]["top"]] == ["kim_03"]
    assert boards["mystery"]["top"][0]["cases_solved"] == 1
    assert boards["kitchen"]["top"][0]["total_score"] == 8
    assert boards["quiz"]["top"][0]["total_points"] == 30
    for board in boards.values():
        assert board["rule"]
        for row in board["top"]:
            assert set(row) <= {"rank", "username", "game_id", "cases_solved", "questions_used", "total_score",
                                "redos", "total_points", "games_finished"}
    text = json.dumps(boards)
    assert "@" not in text and "user_id" not in text


def test_board_ranks_by_its_own_rule(arcade, services):
    ali, sam = arcade("ali_01"), arcade("sam_02")
    win_mystery(ali)
    win_mystery(sam)
    win_mystery(sam)
    finish_kitchen(ali, ["rock"])
    top = ali.get("/leaderboard/mystery").json()["top"]
    assert [(row["rank"], row["username"]) for row in top] == [(1, "sam_02"), (2, "ali_01")]
    kitchen = ali.get("/leaderboard/kitchen").json()["top"]
    assert kitchen[0]["total_score"] == 0


def test_players_see_their_own_rank_outside_the_top(arcade, services, monkeypatch):
    monkeypatch.setattr(results, "BOARD_SIZE", 1)
    ali, sam = arcade("ali_01"), arcade("sam_02")
    win_mystery(sam)
    win_mystery(sam)
    win_mystery(ali)
    board = ali.get("/leaderboard/mystery").json()
    assert [row["username"] for row in board["top"]] == ["sam_02"]
    assert board["you"]["rank"] == 2 and board["you"]["username"] == "ali_01"


def test_deleting_an_account_removes_it_from_every_board(arcade, services):
    ali, sam = arcade("ali_01"), arcade("sam_02")
    win_mystery(ali)
    finish_quiz(ali)
    win_mystery(sam)
    assert ali.post("/account/delete", json={"password": PASSWORD}).status_code == 200
    for game in results.GAMES:
        names = [row["username"] for row in sam.get(f"/leaderboard/{game}").json()["top"]]
        assert "ali_01" not in names


def test_unknown_board_is_not_found(arcade, services):
    assert arcade("ali_01").get("/leaderboard/casino").status_code == 404


def test_oversized_requests_are_refused(arcade, services):
    ali = arcade("ali_01")
    reply = ali.post("/games/kitchen/orders", content=b'{"ingredients": ["' + b"a" * 20000 + b'"]}',
                     headers={"content-type": "application/json"})
    assert reply.status_code == 413


def test_no_response_leaks_secrets_or_other_players_data(arcade, services):
    ali, sam = arcade("ali_01"), arcade("sam_02")
    replies = []
    game_id = ali.post("/games/mystery/games", json={}).json()["id"]
    replies.append(ali.post(f"/games/mystery/games/{game_id}/confirm", json={"confirmed": True}))
    job_id = ali.post("/games/kitchen/orders", json={"ingredients": ["rice"]}).json()["id"]
    replies.append(ali.get(f"/games/kitchen/orders/{job_id}"))
    replies.append(ali.post("/games/quiz/games", json={"topic": "Space"}))
    replies += [ali.get(f"/leaderboard/{game}") for game in results.GAMES]
    replies += [sam.get(f"/leaderboard/{game}") for game in results.GAMES]
    replies += [ali.get("/me"), sam.get("/me"), ali.get("/health/games"), sam.get(f"/games/mystery/games/{game_id}")]
    with database.SessionLocal() as session:
        hashes = [user.password_hash for user in session.query(database.User).all()]
        refresh = [row.token_hash for row in session.query(security.RefreshToken).all()]
    from arcade import setting

    forbidden = [proxy.INTERNAL_SECRET, setting("JWT_SECRET"), "$argon2", PASSWORD, *hashes, *refresh, "Traceback"]
    for reply in replies:
        for secret in forbidden:
            assert secret not in reply.text
        assert sam.email not in reply.text or reply.request.url.path == "/me"
        assert ali.email not in reply.text
