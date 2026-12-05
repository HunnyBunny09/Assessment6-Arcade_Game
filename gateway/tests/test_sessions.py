import time

import jwt
import pytest
from fastapi.testclient import TestClient

import config
import db as database
import limits
import mailer
import security
from main import app

EMAIL = "ali@arcadeplayer.com"
GOOD = "Blue-Kettle-Sunrise-42"
NEW = "Green-Teapot-Midnight-77"
WRONG = "Not-The-Right-One-99"
REGISTER = {"email": EMAIL, "username": "ali_01", "password": GOOD, "password_again": GOOD}
GAME_PATHS = ["/games/mystery/games", "/games/kitchen/orders", "/games/quiz/games", "/games/mystery/games/abc/ask"]


@pytest.fixture
def client(fresh_redis):
    database.Base.metadata.drop_all(database.engine)
    database.Base.metadata.create_all(database.engine)
    with TestClient(app, base_url="https://testserver") as test_client:
        yield test_client


@pytest.fixture
def outbox(monkeypatch):
    sent = []
    monkeypatch.setattr(mailer, "send_reset", lambda email, token: sent.append((email, token)))
    return sent


def signed_in_client(client, email=EMAIL, password=GOOD):
    client.post("/auth/register", json={**REGISTER, "email": email, "password": password, "password_again": password})
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return client


def fresh():
    return TestClient(app, base_url="https://testserver")


def with_cookie(token):
    return {"Cookie": f"{security.ACCESS_COOKIE}={token}"}


def player_id():
    with database.SessionLocal() as session:
        return session.query(database.User).one().id


def test_sign_in_sets_safe_cookies(client):
    client.post("/auth/register", json=REGISTER)
    response = client.post("/auth/login", json={"email": EMAIL, "password": GOOD})
    cookies = response.headers.get_list("set-cookie")
    access = next(c for c in cookies if c.startswith(security.ACCESS_COOKIE))
    refresh = next(c for c in cookies if c.startswith(security.REFRESH_COOKIE))
    for cookie in (access, refresh):
        assert "HttpOnly" in cookie and "Secure" in cookie and "samesite" in cookie.lower()
    assert "Path=/auth" in refresh
    assert EMAIL not in " ".join(cookies)


def test_me_works_with_the_cookie_and_not_without(client):
    signed_in_client(client)
    assert client.get("/me").json()["username"] == "ali_01"
    with fresh() as stranger:
        assert stranger.get("/me").status_code == 401


def test_sixth_wrong_password_gets_429_and_works_again_after_the_wait(client, monkeypatch):
    client.post("/auth/register", json=REGISTER)
    monkeypatch.setitem(config.LIMITS, "login", (5, 2))
    codes = [client.post("/auth/login", json={"email": EMAIL, "password": WRONG}).status_code for _ in range(6)]
    assert codes == [401, 401, 401, 401, 401, 429]
    blocked = client.post("/auth/login", json={"email": EMAIL, "password": GOOD})
    assert blocked.status_code == 429
    assert 1 <= int(blocked.headers["Retry-After"]) <= 3
    assert blocked.json()["code"] == "too_many_requests"
    time.sleep(2.2)
    assert client.post("/auth/login", json={"email": EMAIL, "password": GOOD}).status_code == 200


def test_the_real_login_limit_is_five_per_fifteen_minutes(client):
    client.post("/auth/register", json=REGISTER)
    for _ in range(5):
        client.post("/auth/login", json={"email": EMAIL, "password": WRONG})
    blocked = client.post("/auth/login", json={"email": EMAIL, "password": WRONG})
    assert blocked.status_code == 429
    assert 800 < int(blocked.headers["Retry-After"]) <= 901


def test_a_successful_sign_in_clears_the_failure_count(client):
    client.post("/auth/register", json=REGISTER)
    for _ in range(4):
        client.post("/auth/login", json={"email": EMAIL, "password": WRONG})
    assert client.post("/auth/login", json={"email": EMAIL, "password": GOOD}).status_code == 200
    codes = [client.post("/auth/login", json={"email": EMAIL, "password": WRONG}).status_code for _ in range(5)]
    assert codes == [401] * 5


def test_a_forged_forwarded_for_header_does_not_dodge_the_limit(client):
    client.post("/auth/register", json=REGISTER)
    codes = []
    for number in range(6):
        response = client.post("/auth/login", json={"email": EMAIL, "password": WRONG},
                               headers={"X-Forwarded-For": f"10.0.0.{number}"})
        codes.append(response.status_code)
    assert codes[-1] == 429


def test_register_and_forgot_are_limited(client, outbox, monkeypatch):
    monkeypatch.setitem(config.LIMITS, "register", (2, 3600))
    codes = [client.post("/auth/register", json={**REGISTER, "email": f"p{n}@arcadeplayer.com",
                                                  "username": f"player_{n}"}).status_code for n in range(3)]
    assert codes == [201, 201, 429]
    codes = [client.post("/auth/forgot", json={"email": EMAIL}).status_code for _ in range(4)]
    assert codes == [200, 200, 200, 429]


def test_tampered_token_is_refused(client):
    signed_in_client(client)
    header, payload, signature = client.cookies.get(security.ACCESS_COOKIE).split(".")
    forged = f"{header}.{payload[:-2]}AA.{signature}"
    with fresh() as other:
        assert other.get("/me", headers=with_cookie(forged)).status_code == 401


def test_token_five_minutes_after_expiry_is_refused(client):
    signed_in_client(client)
    issued = int(time.time()) - config.ACCESS_MINUTES * 60 - 300
    claims = {"sub": str(player_id()), "iat": issued, "exp": issued + config.ACCESS_MINUTES * 60,
              "jti": "old", "role": "player", "ver": 0}
    token = jwt.encode(claims, security.JWT_SECRET, algorithm=config.JWT_ALGORITHM)
    with fresh() as other:
        assert other.get("/me", headers=with_cookie(token)).status_code == 401


def test_cancelled_token_is_refused_after_sign_out_everywhere(client):
    signed_in_client(client)
    old = client.cookies.get(security.ACCESS_COOKIE)
    assert client.post("/auth/logout-all").status_code == 200
    with fresh() as other:
        assert other.get("/me", headers=with_cookie(old)).status_code == 401


def test_refresh_rotates_and_a_reused_refresh_token_is_refused(client):
    signed_in_client(client)
    old_refresh = client.cookies.get(security.REFRESH_COOKIE)
    assert client.post("/auth/refresh").status_code == 200
    assert client.cookies.get(security.REFRESH_COOKIE) != old_refresh
    with fresh() as thief:
        stolen = {"Cookie": f"{security.REFRESH_COOKIE}={old_refresh}"}
        assert thief.post("/auth/refresh", headers=stolen).status_code == 401
    assert client.post("/auth/refresh").status_code == 401


def test_sign_out_ends_the_session(client):
    signed_in_client(client)
    assert client.post("/auth/logout").status_code == 200
    assert client.post("/auth/refresh").status_code == 401
    assert client.get("/me").status_code == 401


def test_password_reset_signs_out_old_sessions(client, outbox):
    signed_in_client(client)
    old = client.cookies.get(security.ACCESS_COOKIE)
    client.post("/auth/forgot", json={"email": EMAIL})
    client.post("/auth/reset", json={"token": outbox[-1][1], "password": NEW, "password_again": NEW})
    with fresh() as other:
        assert other.get("/me", headers=with_cookie(old)).status_code == 401


@pytest.mark.parametrize("path", GAME_PATHS)
def test_signed_out_game_calls_get_401(client, path):
    assert client.post(path, json={}).status_code == 401
    assert client.get(path).status_code == 401


@pytest.fixture
def services_down(monkeypatch):
    import httpx
    import proxy

    def refuse(request):
        raise httpx.ConnectError("not running", request=request)

    monkeypatch.setattr(proxy, "TRANSPORT", httpx.MockTransport(refuse))


def test_signed_in_game_calls_pass_the_guard_and_are_rate_limited(client, monkeypatch, services_down):
    signed_in_client(client)
    monkeypatch.setitem(config.LIMITS, "action", (2, 60))
    codes = [client.get("/games/mystery/games/" + "a" * 32).status_code for _ in range(3)]
    assert codes == [503, 503, 429]


def test_new_games_are_limited_per_player(client, monkeypatch, services_down):
    signed_in_client(client)
    monkeypatch.setitem(config.LIMITS, "new_game", (1, 3600))
    codes = [client.post("/games/mystery/games", json={}).status_code for _ in range(2)]
    assert codes == [503, 429]


def test_daily_model_budget(fresh_redis, monkeypatch):
    monkeypatch.setattr(config, "DAILY_MODEL_ACTIONS", 2)
    limits.take_daily_model_action(7)
    limits.take_daily_model_action(7)
    with pytest.raises(Exception) as error:
        limits.take_daily_model_action(7)
    assert error.value.status_code == 429
    assert int(error.value.headers["Retry-After"]) <= 86401
    limits.take_daily_model_action(8)


def test_limit_keys_never_hold_raw_emails(client, fresh_redis):
    client.post("/auth/register", json=REGISTER)
    client.post("/auth/login", json={"email": EMAIL, "password": WRONG})
    assert all(EMAIL not in key for key in fresh_redis.keys("*"))


def test_change_username_and_password_need_the_current_password(client):
    signed_in_client(client)
    bad = client.post("/account/username", json={"current_password": WRONG, "username": "new_name"})
    assert bad.status_code == 403
    assert client.post("/account/username", json={"current_password": GOOD, "username": "new_name"}).json()["username"] == "new_name"
    bad = client.post("/account/password", json={"current_password": WRONG, "password": NEW, "password_again": NEW})
    assert bad.status_code == 403
    assert client.post("/account/password", json={"current_password": GOOD, "password": NEW, "password_again": NEW}).status_code == 200


def test_delete_account_needs_the_password_and_signs_out(client):
    signed_in_client(client)
    assert client.post("/account/delete", json={"password": WRONG}).status_code == 403
    assert client.post("/account/delete", json={"password": GOOD}).status_code == 200
    assert client.get("/me").status_code == 401
    with database.SessionLocal() as session:
        assert session.query(database.User).count() == 0
