import base64
import json
import time
from datetime import timedelta

import jwt
import pytest
from fastapi import HTTPException
from sqlalchemy import text, update

import accounts
import config
import db as database
import mailer
import security

EMAIL = "ali@arcadeplayer.com"
GOOD = "Blue-Kettle-Sunrise-42"
NEW = "Green-Teapot-Midnight-77"


class FakeRequest:
    def __init__(self, access_token=None):
        self.cookies = {security.ACCESS_COOKIE: access_token} if access_token else {}


@pytest.fixture
def db():
    database.Base.metadata.drop_all(database.engine)
    database.Base.metadata.create_all(database.engine)
    with database.SessionLocal() as session:
        yield session


@pytest.fixture
def user(db):
    return accounts.register(db, EMAIL, "ali_01", GOOD, GOOD)


@pytest.fixture
def outbox(monkeypatch):
    sent = []
    monkeypatch.setattr(mailer, "send_reset", lambda email, token: sent.append((email, token)))
    return sent


def signed(claims, secret=None, algorithm=None):
    return jwt.encode(claims, secret or security.JWT_SECRET, algorithm=algorithm or config.JWT_ALGORITHM)


def claims_for(user, **changes):
    issued = int(time.time())
    claims = {"sub": str(user.id), "iat": issued, "exp": issued + 900, "jti": "abc123",
              "role": user.role, "ver": user.token_version}
    claims.update(changes)
    return {key: value for key, value in claims.items() if value is not None}


def refused(db, token):
    with pytest.raises(HTTPException) as error:
        security.current_player(FakeRequest(token), db)
    assert error.value.status_code == 401
    return error.value


def test_access_token_has_the_required_claims_and_nothing_private(user):
    token = security.make_access_token(user)
    claims = jwt.decode(token, options={"verify_signature": False})
    assert set(claims) == {"sub", "iat", "exp", "jti", "role", "ver"}
    assert claims["sub"] == str(user.id)
    assert claims["exp"] - claims["iat"] == config.ACCESS_MINUTES * 60
    assert EMAIL not in token and EMAIL not in json.dumps(claims)
    assert jwt.get_unverified_header(token)["alg"] == "HS256"


def test_valid_token_lets_the_player_in(db, user):
    token = security.make_access_token(user)
    assert security.current_player(FakeRequest(token), db).id == user.id


def test_no_cookie_is_refused(db, user):
    error = refused(db, None)
    assert error.detail == security.NOT_SIGNED_IN


def test_tampered_token_is_refused(db, user):
    header, payload, signature = security.make_access_token(user).split(".")
    claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    claims["role"] = "admin"
    forged = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
    refused(db, f"{header}.{forged}.{signature}")


def test_token_signed_with_another_secret_is_refused(db, user):
    refused(db, signed(claims_for(user), secret="x" * 40))


def test_token_with_algorithm_none_is_refused(db, user):
    refused(db, jwt.encode(claims_for(user), None, algorithm="none"))


def test_token_missing_a_required_claim_is_refused(db, user):
    refused(db, signed(claims_for(user, jti=None)))


def test_token_five_minutes_after_expiry_is_refused(db, user):
    issued = int(time.time()) - config.ACCESS_MINUTES * 60 - 300
    refused(db, signed(claims_for(user, iat=issued, exp=issued + config.ACCESS_MINUTES * 60)))


def test_revoked_token_is_refused_and_a_new_one_works(db, user):
    old = security.make_access_token(user)
    security.revoke_player(db, user.id)
    refused(db, old)
    db.refresh(user)
    assert security.current_player(FakeRequest(security.make_access_token(user)), db).id == user.id


def test_token_of_a_deleted_player_is_refused(db, user):
    token = security.make_access_token(user)
    accounts.delete_account(db, user, GOOD)
    refused(db, token)


def test_only_the_refresh_token_hash_is_stored(db, user):
    token = security.make_refresh_token(db, user)
    stored = db.scalar(text("select token_hash from refresh_tokens"))
    assert stored == security.hashed(token)
    assert stored != token


def test_refresh_token_rotates(db, user):
    first = security.make_refresh_token(db, user)
    same_user, second = security.rotate_refresh_token(db, first)
    assert same_user.id == user.id
    assert second != first
    security.rotate_refresh_token(db, second)


def test_reused_refresh_token_ends_the_whole_family(db, user):
    first = security.make_refresh_token(db, user)
    _, second = security.rotate_refresh_token(db, first)
    with pytest.raises(HTTPException):
        security.rotate_refresh_token(db, first)
    with pytest.raises(HTTPException):
        security.rotate_refresh_token(db, second)


def test_expired_refresh_token_is_refused(db, user):
    token = security.make_refresh_token(db, user)
    db.execute(update(security.RefreshToken).values(expires_at=database.now() - timedelta(minutes=1)))
    db.commit()
    with pytest.raises(HTTPException):
        security.rotate_refresh_token(db, token)


def test_unknown_refresh_token_is_refused(db, user):
    with pytest.raises(HTTPException):
        security.rotate_refresh_token(db, "made-up-token")


def test_sign_out_ends_the_refresh_token(db, user):
    token = security.make_refresh_token(db, user)
    security.end_session(db, token)
    with pytest.raises(HTTPException):
        security.rotate_refresh_token(db, token)


def test_password_reset_signs_out_every_old_session(db, user, outbox):
    old_access = security.make_access_token(user)
    old_refresh = security.make_refresh_token(db, user)
    accounts.request_reset(db, EMAIL)
    accounts.reset_password(db, outbox[-1][1], NEW)
    refused(db, old_access)
    with pytest.raises(HTTPException):
        security.rotate_refresh_token(db, old_refresh)
