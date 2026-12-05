import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

import accounts
import db as database
import mailer
from main import FORGOT_REPLY, app

EMAIL = "ali@arcadeplayer.com"
GOOD = "Blue-Kettle-Sunrise-42"
NEW = "Green-Teapot-Midnight-77"
WRONG = "Not-The-Right-One-99"
REGISTER = {"email": EMAIL, "username": "ali_01", "password": GOOD, "password_again": GOOD}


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


def stored_hash():
    with database.SessionLocal() as session:
        return session.scalar(text("select password_hash from users"))


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_register_returns_only_public_fields(client):
    response = client.post("/auth/register", json=REGISTER)
    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"username", "game_id"}
    assert body["username"] == "ali_01"
    assert body["game_id"].startswith("GA-")


def test_weak_password_gets_a_clear_message(client):
    response = client.post("/auth/register", json={**REGISTER, "password": "short", "password_again": "short"})
    assert response.status_code == 400
    assert response.json()["code"] == "invalid_input"
    assert "at least 10" in response.json()["message"]


def test_duplicate_email_in_other_capitals_is_409(client):
    client.post("/auth/register", json=REGISTER)
    response = client.post("/auth/register", json={**REGISTER, "email": "ALI@ArcadePlayer.com", "username": "other_1"})
    assert response.status_code == 409
    assert response.json()["code"] == "taken"


def test_login_works(client):
    client.post("/auth/register", json=REGISTER)
    response = client.post("/auth/login", json={"email": EMAIL, "password": GOOD})
    assert response.status_code == 200
    assert set(response.json()) == {"username", "game_id"}


def test_wrong_password_and_unknown_email_get_identical_replies(client):
    client.post("/auth/register", json=REGISTER)
    wrong = client.post("/auth/login", json={"email": EMAIL, "password": WRONG})
    unknown = client.post("/auth/login", json={"email": "nobody@arcadeplayer.com", "password": WRONG})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_forgot_gives_the_same_reply_for_any_email(client, outbox):
    client.post("/auth/register", json=REGISTER)
    known = client.post("/auth/forgot", json={"email": EMAIL})
    unknown = client.post("/auth/forgot", json={"email": "nobody@arcadeplayer.com"})
    broken = client.post("/auth/forgot", json={"email": "not-an-email"})
    assert known.status_code == unknown.status_code == broken.status_code == 200
    assert known.json() == unknown.json() == broken.json() == {"message": FORGOT_REPLY}
    assert len(outbox) == 1


def test_reset_route_works_once(client, outbox):
    client.post("/auth/register", json=REGISTER)
    client.post("/auth/forgot", json={"email": EMAIL})
    token = outbox[-1][1]
    body = {"token": token, "password": NEW, "password_again": NEW}
    assert client.post("/auth/reset", json=body).status_code == 200
    assert client.post("/auth/login", json={"email": EMAIL, "password": NEW}).status_code == 200
    assert client.post("/auth/reset", json=body).status_code == 400


def test_validation_errors_never_echo_the_input(client):
    response = client.post("/auth/login", json={"email": EMAIL, "password": ["Secret-Echo-Check-77"]})
    assert response.status_code == 422
    assert "Secret-Echo-Check-77" not in response.text


def test_private_answers_are_not_cached(client):
    response = client.post("/auth/login", json={"email": EMAIL, "password": WRONG})
    assert response.headers["Cache-Control"] == "no-store"


def test_no_route_ever_returns_a_password_hash_or_token(client, outbox):
    replies = [client.post("/auth/register", json=REGISTER)]
    first_hash = stored_hash()
    replies.append(client.post("/auth/register", json=REGISTER))
    replies.append(client.post("/auth/login", json={"email": EMAIL, "password": GOOD}))
    replies.append(client.post("/auth/login", json={"email": EMAIL, "password": WRONG}))
    replies.append(client.post("/auth/forgot", json={"email": EMAIL}))
    token = outbox[-1][1]
    reset = {"token": token, "password": NEW, "password_again": NEW}
    replies.append(client.post("/auth/reset", json=reset))
    replies.append(client.post("/auth/reset", json=reset))
    replies.append(client.post("/auth/login", json={"email": EMAIL, "password": NEW}))
    replies.append(client.post("/auth/login", json={"email": EMAIL, "password": ["Secret-Echo-Check-77"]}))
    secrets = [GOOD, NEW, first_hash, stored_hash(), "$argon2", token, accounts.digest(token)]
    for reply in replies:
        for secret in secrets:
            assert secret not in reply.text
