import hashlib
import secrets
import time
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import HTTPException
from sqlalchemy import DateTime, ForeignKey, String, update
from sqlalchemy.orm import Mapped, mapped_column

import config
from arcade import setting
from db import Base, User, now

ACCESS_COOKIE = "arcade_access"
REFRESH_COOKIE = "arcade_refresh"
REFRESH_PATH = "/auth"
NOT_SIGNED_IN = "Please sign in again."
JWT_SECRET = setting("JWT_SECRET")
if len(JWT_SECRET.encode()) < 32:
    raise RuntimeError("JWT_SECRET must be at least 32 random bytes. Make a new one and put it in .env")


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    family: Mapped[str] = mapped_column(String(32), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


def signed_out():
    return HTTPException(401, NOT_SIGNED_IN)


def hashed(token):
    return hashlib.sha256(token.encode()).hexdigest()


def as_utc(moment):
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


def make_access_token(user):
    issued = int(time.time())
    claims = {
        "sub": str(user.id),
        "iat": issued,
        "exp": issued + config.ACCESS_MINUTES * 60,
        "jti": uuid.uuid4().hex,
        "role": user.role,
        "ver": user.token_version,
    }
    return jwt.encode(claims, JWT_SECRET, algorithm=config.JWT_ALGORITHM)


def read_token(token):
    try:
        return jwt.decode(token or "", JWT_SECRET, algorithms=[config.JWT_ALGORITHM],
                          options={"require": ["exp", "sub", "jti"]})
    except jwt.InvalidTokenError:
        raise signed_out()


def make_refresh_token(db, user, family=None):
    token = secrets.token_urlsafe(32)
    db.add(RefreshToken(token_hash=hashed(token), user_id=user.id, family=family or uuid.uuid4().hex,
                        expires_at=now() + timedelta(days=config.REFRESH_DAYS)))
    db.commit()
    return token


def revoke_family(db, family):
    db.execute(update(RefreshToken)
               .where(RefreshToken.family == family, RefreshToken.revoked_at.is_(None))
               .values(revoked_at=now()))
    db.commit()


def rotate_refresh_token(db, token):
    row = db.get(RefreshToken, hashed(token or ""))
    if row is None or row.revoked_at is not None or as_utc(row.expires_at) <= now():
        raise signed_out()
    if row.used_at is not None:
        revoke_family(db, row.family)
        raise signed_out()
    user = db.get(User, row.user_id)
    if user is None:
        raise signed_out()
    row.used_at = now()
    db.commit()
    return user, make_refresh_token(db, user, row.family)


def end_session(db, token):
    row = db.get(RefreshToken, hashed(token or ""))
    if row is not None:
        revoke_family(db, row.family)


def revoke_player(db, user_id):
    user = db.get(User, user_id)
    if user is not None:
        user.token_version += 1
    db.execute(update(RefreshToken)
               .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
               .values(revoked_at=now()))
    db.commit()


def current_player(request, db):
    claims = read_token(request.cookies.get(ACCESS_COOKIE))
    try:
        user_id = int(claims["sub"])
    except (TypeError, ValueError):
        raise signed_out()
    user = db.get(User, user_id)
    if user is None or claims.get("ver") != user.token_version:
        raise signed_out()
    return user


def set_session_cookies(response, access_token, refresh_token):
    response.set_cookie(ACCESS_COOKIE, access_token, max_age=config.ACCESS_MINUTES * 60,
                        httponly=True, secure=True, samesite="lax", path="/")
    response.set_cookie(REFRESH_COOKIE, refresh_token, max_age=config.REFRESH_DAYS * 86400,
                        httponly=True, secure=True, samesite="strict", path=REFRESH_PATH)


def clear_session_cookies(response):
    response.delete_cookie(ACCESS_COOKIE, path="/", httponly=True, secure=True, samesite="lax")
    response.delete_cookie(REFRESH_COOKIE, path=REFRESH_PATH, httponly=True, secure=True, samesite="strict")
