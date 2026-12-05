import logging
import statistics
import time
from datetime import timedelta

import pytest
from sqlalchemy import text, update

import accounts
import db as database
import mailer
from accounts import AccountError

EMAIL = "ali@arcadeplayer.com"
USERNAME = "ali_01"
GOOD = "Blue-Kettle-Sunrise-42"
NEW = "Green-Teapot-Midnight-77"


@pytest.fixture
def db():
    database.Base.metadata.drop_all(database.engine)
    database.Base.metadata.create_all(database.engine)
    with database.SessionLocal() as session:
        yield session


@pytest.fixture
def outbox(monkeypatch):
    sent = []
    monkeypatch.setattr(mailer, "send_reset", lambda email, token: sent.append((email, token)))
    return sent


def make_user(db, email=EMAIL, username=USERNAME, password=GOOD):
    return accounts.register(db, email, username, password, password)


def reset_token_for(db, outbox, email=EMAIL):
    accounts.request_reset(db, email)
    return outbox[-1][1]


@pytest.mark.parametrize("password, username", [
    ("Short1!", USERNAME),
    ("x" * 257, USERNAME),
    ("password123", USERNAME),
    ("PASSWORD123", USERNAME),
    (EMAIL, USERNAME),
    ("Kettle_King1", "kettle_king1"),
])
def test_weak_password_is_refused(db, password, username):
    with pytest.raises(AccountError):
        accounts.register(db, EMAIL, username, password, password)
    assert db.scalar(text("select count(*) from users")) == 0


def test_password_boxes_must_match(db):
    with pytest.raises(AccountError):
        accounts.register(db, EMAIL, USERNAME, GOOD, GOOD + "x")


@pytest.mark.parametrize("username", ["ab", "a" * 21, "has space", "bad!name", "admin", "Admin", "ROOT"])
def test_bad_username_is_refused(db, username):
    with pytest.raises(AccountError):
        accounts.register(db, EMAIL, username, GOOD, GOOD)


def test_email_is_trimmed_and_lowercased(db):
    user = make_user(db, email="  Ali@ArcadePlayer.COM  ")
    assert user.email == EMAIL


def test_same_email_in_different_capitals_is_refused(db):
    make_user(db)
    with pytest.raises(AccountError) as error:
        make_user(db, email="ALI@ArcadePlayer.com", username="someone_else")
    assert error.value.status == 409


def test_same_username_in_different_capitals_is_refused(db):
    make_user(db)
    with pytest.raises(AccountError) as error:
        make_user(db, email="other@arcadeplayer.com", username="ALI_01")
    assert error.value.status == 409


def test_correct_login_works(db):
    make_user(db)
    assert accounts.login(db, "  ALI@arcadeplayer.com ", GOOD).username == USERNAME


def test_wrong_password_and_unknown_email_look_the_same(db):
    make_user(db)
    with pytest.raises(AccountError) as wrong_password:
        accounts.login(db, EMAIL, "Not-The-Right-One-99")
    with pytest.raises(AccountError) as unknown_email:
        accounts.login(db, "nobody@arcadeplayer.com", "Not-The-Right-One-99")
    with pytest.raises(AccountError) as bad_format:
        accounts.login(db, "not-an-email", "Not-The-Right-One-99")
    assert wrong_password.value.message == unknown_email.value.message == bad_format.value.message
    assert wrong_password.value.status == unknown_email.value.status == bad_format.value.status == 401


def timed_login(db, email):
    started = time.perf_counter()
    with pytest.raises(AccountError):
        accounts.login(db, email, "Not-The-Right-One-99")
    return time.perf_counter() - started


def test_wrong_password_and_unknown_email_take_similar_time(db):
    make_user(db)
    known = statistics.median(timed_login(db, EMAIL) for _ in range(5))
    unknown = statistics.median(timed_login(db, "nobody@arcadeplayer.com") for _ in range(5))
    assert unknown > known * 0.5
    assert known > unknown * 0.5


def test_password_is_stored_only_as_an_argon2_hash(db):
    make_user(db)
    row = db.execute(text("select * from users")).mappings().one()
    assert row["password_hash"].startswith("$argon2")
    assert row["password_hash"] != GOOD
    for value in row.values():
        assert GOOD not in str(value)
    assert accounts.hasher.verify(row["password_hash"], GOOD)


def test_same_password_gets_a_different_hash_each_time(db):
    first = make_user(db)
    second = make_user(db, email="sam@arcadeplayer.com", username="sam_02")
    assert first.password_hash != second.password_hash


def test_password_never_reaches_the_logs(db, outbox, caplog):
    caplog.set_level(logging.DEBUG, logger="accounts")
    caplog.set_level(logging.DEBUG, logger="mailer")
    user = make_user(db)
    accounts.login(db, EMAIL, GOOD)
    with pytest.raises(AccountError):
        accounts.login(db, EMAIL, "Not-The-Right-One-99")
    token = reset_token_for(db, outbox)
    accounts.reset_password(db, token, NEW)
    assert GOOD not in caplog.text
    assert NEW not in caplog.text
    assert user.password_hash not in caplog.text
    assert token not in caplog.text


def test_forgot_password_gives_nothing_away(db, outbox):
    make_user(db)
    assert accounts.request_reset(db, "nobody@arcadeplayer.com") is None
    assert accounts.request_reset(db, "not-an-email") is None
    assert outbox == []
    assert accounts.request_reset(db, EMAIL) is None
    assert len(outbox) == 1


def test_only_the_token_hash_is_stored(db, outbox):
    make_user(db)
    token = reset_token_for(db, outbox)
    stored = db.scalar(text("select token_hash from reset_tokens"))
    assert stored == accounts.digest(token)
    assert stored != token


def test_reset_link_works_once_then_fails(db, outbox):
    make_user(db)
    token = reset_token_for(db, outbox)
    accounts.reset_password(db, token, NEW)
    assert accounts.login(db, EMAIL, NEW).username == USERNAME
    with pytest.raises(AccountError):
        accounts.login(db, EMAIL, GOOD)
    with pytest.raises(AccountError):
        accounts.reset_password(db, token, "Another-Strong-Pass-55")


def test_expired_reset_link_fails(db, outbox):
    make_user(db)
    token = reset_token_for(db, outbox)
    db.execute(update(database.ResetToken).values(expires_at=database.now() - timedelta(minutes=1)))
    db.commit()
    with pytest.raises(AccountError):
        accounts.reset_password(db, token, NEW)


def test_unknown_reset_token_fails(db):
    with pytest.raises(AccountError):
        accounts.reset_password(db, "made-up-token", NEW)


def test_reset_follows_the_password_rules(db, outbox):
    make_user(db)
    token = reset_token_for(db, outbox)
    with pytest.raises(AccountError):
        accounts.reset_password(db, token, "password123")
    accounts.reset_password(db, token, NEW)


def test_reset_ends_existing_sessions(db, outbox):
    user = make_user(db)
    before = user.token_version
    token = reset_token_for(db, outbox)
    accounts.reset_password(db, token, NEW)
    db.refresh(user)
    assert user.token_version == before + 1


def test_change_password_needs_the_current_password(db):
    user = make_user(db)
    with pytest.raises(AccountError):
        accounts.change_password(db, user, "Wrong-Current-Pass-1", NEW, NEW)
    accounts.change_password(db, user, GOOD, NEW, NEW)
    assert accounts.login(db, EMAIL, NEW)


def test_change_username_needs_the_current_password(db):
    user = make_user(db)
    with pytest.raises(AccountError):
        accounts.change_username(db, user, "Wrong-Current-Pass-1", "new_name")
    accounts.change_username(db, user, GOOD, "new_name")
    assert accounts.login(db, EMAIL, GOOD).username == "new_name"


def test_delete_account_needs_the_password_and_removes_the_player(db, outbox):
    user = make_user(db)
    reset_token_for(db, outbox)
    with pytest.raises(AccountError):
        accounts.delete_account(db, user, "Wrong-Current-Pass-1")
    accounts.delete_account(db, user, GOOD)
    assert db.scalar(text("select count(*) from users")) == 0
    assert db.scalar(text("select count(*) from reset_tokens")) == 0
