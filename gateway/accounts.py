import hashlib
import logging
import re
import secrets
from datetime import timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from email_validator import EmailNotValidError, validate_email
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError

import config
import mailer
import security
from db import ResetToken, User, now

hasher = PasswordHasher()
DUMMY_HASH = hasher.hash(secrets.token_urlsafe(16))
LOGIN_FAILED = "Email or password is wrong."
RESET_FAILED = "This reset link is invalid or has expired."
GAME_ID_PREFIX = "GA-"
GAME_ID_LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
log = logging.getLogger("accounts")


class AccountError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


def clean_email(email):
    try:
        return validate_email(email.strip(), check_deliverability=False).normalized.lower()
    except EmailNotValidError:
        raise AccountError("Type a real email address.")


def check_username(username):
    username = (username or "").strip()
    if not re.fullmatch(config.USERNAME_PATTERN, username):
        raise AccountError("Username must be 3 to 20 letters, numbers or underscores.")
    if username.lower() in config.RESERVED_NAMES:
        raise AccountError("That username is not allowed. Please choose another.")
    return username


def check_password(password, email, username):
    password = password or ""
    if len(password) < config.MIN_PASSWORD:
        raise AccountError(f"Password must be at least {config.MIN_PASSWORD} characters.")
    if len(password) > config.MAX_PASSWORD:
        raise AccountError(f"Password must be at most {config.MAX_PASSWORD} characters.")
    lowered = password.lower()
    if lowered in config.COMMON_PASSWORDS:
        raise AccountError("That password is too common. Please choose another.")
    if lowered in {(email or "").lower(), (username or "").lower()}:
        raise AccountError("Password must not be the same as your email or username.")


def new_game_id():
    return GAME_ID_PREFIX + "".join(secrets.choice(GAME_ID_LETTERS) for _ in range(8))


def find_user(db, email):
    return db.scalar(select(User).where(func.lower(User.email) == email.lower()))


def register(db, email, username, password, again):
    email = clean_email(email or "")
    username = check_username(username)
    check_password(password, email, username)
    if password != again:
        raise AccountError("The two passwords do not match.")
    user = User(email=email, username=username, game_id=new_game_id(), password_hash=hasher.hash(password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AccountError("That email or username is taken.", 409)
    return user


def login(db, email, password):
    password = password or ""
    try:
        user = find_user(db, clean_email(email or ""))
    except AccountError:
        user = None
    if len(password) > config.MAX_PASSWORD:
        user = None
        password = password[: config.MAX_PASSWORD]
    if user is None:
        try:
            hasher.verify(DUMMY_HASH, password)
        except VerificationError:
            pass
        raise AccountError(LOGIN_FAILED, 401)
    try:
        hasher.verify(user.password_hash, password)
    except (VerificationError, InvalidHashError):
        raise AccountError(LOGIN_FAILED, 401)
    if hasher.check_needs_rehash(user.password_hash):
        user.password_hash = hasher.hash(password)
        db.commit()
    return user


def request_reset(db, email):
    try:
        user = find_user(db, clean_email(email or ""))
    except AccountError:
        return
    if user is None:
        return
    token = secrets.token_urlsafe(32)
    db.add(ResetToken(token_hash=digest(token), user_id=user.id,
                      expires_at=now() + timedelta(minutes=config.RESET_MINUTES)))
    db.commit()
    try:
        mailer.send_reset(user.email, token)
    except Exception:
        log.warning("reset_mail_failed")


def as_utc(moment):
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def reset_password(db, token, new_password):
    row = db.get(ResetToken, digest(token or ""))
    if row is None or row.used_at is not None or as_utc(row.expires_at) <= now():
        raise AccountError(RESET_FAILED, 400)
    user = db.get(User, row.user_id)
    if user is None:
        raise AccountError(RESET_FAILED, 400)
    check_password(new_password, user.email, user.username)
    user.password_hash = hasher.hash(new_password)
    db.execute(update(ResetToken)
               .where(ResetToken.user_id == user.id, ResetToken.used_at.is_(None))
               .values(used_at=now()))
    db.commit()
    security.revoke_player(db, user.id)
    return user


def check_current_password(user, password):
    try:
        hasher.verify(user.password_hash, password or "")
    except (VerificationError, InvalidHashError):
        raise AccountError("Your current password is wrong.", 403)


def change_password(db, user, current_password, new_password, again):
    check_current_password(user, current_password)
    check_password(new_password, user.email, user.username)
    if new_password != again:
        raise AccountError("The two passwords do not match.")
    user.password_hash = hasher.hash(new_password)
    db.commit()
    return user


def change_username(db, user, current_password, new_username):
    check_current_password(user, current_password)
    new_username = check_username(new_username)
    if (current_password or "").lower() == new_username.lower():
        raise AccountError("Password must not be the same as your email or username.")
    user.username = new_username
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise AccountError("That email or username is taken.", 409)
    return user


def delete_account(db, user, password):
    check_current_password(user, password)
    db.delete(user)
    db.commit()


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()
