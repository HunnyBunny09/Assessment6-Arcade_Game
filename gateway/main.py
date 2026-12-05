import json
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

import accounts
import config
import limits
import logs
import proxy
import results
import security
from accounts import AccountError
from db import Base, SessionLocal, engine

ERROR_CODES = {
    400: "invalid_input",
    401: "sign_in_failed",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "taken",
    422: "invalid_input",
    429: "too_many_requests",
    413: "too_large",
    500: "server_error",
    502: "game_error",
    503: "game_unavailable",
    504: "game_timeout",
}
FORGOT_REPLY = "If that email has an account, a link is on its way."
RESET_DONE = "Your password has been changed. Please sign in again."
NEW_GAME_PATHS = {"games", "orders"}
MAX_BODY_BYTES = 16384


@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="AI Arcade gateway", lifespan=lifespan)


def get_db():
    with SessionLocal() as db:
        yield db


def error(status, message, headers=None):
    return JSONResponse({"code": ERROR_CODES.get(status, "error"), "message": message},
                        status_code=status, headers=headers)


@app.exception_handler(AccountError)
async def account_error(request, exc):
    event = "login_failed" if request.url.path == "/auth/login" else "account_refused"
    logs.log_event("warning", event, path=request.url.path, status=exc.status)
    return error(exc.status, exc.message)


@app.exception_handler(RequestValidationError)
async def bad_request(request, exc):
    logs.log_event("warning", "rejected_input", path=request.url.path, reason="wrong_shape",
                   fields=sorted({str(item.get("loc", ["?"])[-1]) for item in exc.errors()}))
    return error(422, "Some fields are missing or in the wrong format.")


@app.exception_handler(StarletteHTTPException)
async def http_error(request, exc):
    message = exc.detail if isinstance(exc.detail, str) else "Request failed."
    if exc.status_code == 401:
        logs.log_event("warning", "not_signed_in", path=request.url.path)
    elif exc.status_code in (413, 422):
        reason = "too_large" if exc.status_code == 413 else "wrong_shape"
        logs.log_event("warning", "rejected_input", path=request.url.path, reason=reason)
    return error(exc.status_code, message, getattr(exc, "headers", None))


@app.exception_handler(Exception)
async def server_error(request, exc):
    logs.log_event("error", "server_error", path=request.url.path, error_type=type(exc).__name__)
    return error(500, "Something went wrong. Please try again.")


@app.middleware("http")
async def no_store(request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Strict-Transport-Security"] = "max-age=31536000"
    return response


logs.add_request_logging(app)


class RegisterBody(BaseModel):
    email: str = Field(max_length=320)
    username: str = Field(max_length=64)
    password: str = Field(max_length=1024)
    password_again: str = Field(max_length=1024)


class LoginBody(BaseModel):
    email: str = Field(max_length=320)
    password: str = Field(max_length=1024)


class ForgotBody(BaseModel):
    email: str = Field(max_length=320)


class ResetBody(BaseModel):
    token: str = Field(max_length=200)
    password: str = Field(max_length=1024)
    password_again: str = Field(max_length=1024)


class PasswordBody(BaseModel):
    current_password: str = Field(max_length=1024)
    password: str = Field(max_length=1024)
    password_again: str = Field(max_length=1024)


class UsernameBody(BaseModel):
    current_password: str = Field(max_length=1024)
    username: str = Field(max_length=64)


class DeleteBody(BaseModel):
    password: str = Field(max_length=1024)


def player_view(user):
    return {"username": user.username, "game_id": user.game_id}


def client_ip(request):
    address = request.client.host if request.client else "unknown"
    forwarded = request.headers.get("x-forwarded-for", "")
    if address in config.TRUSTED_PROXIES and forwarded:
        return forwarded.split(",")[-1].strip() or address
    return address


def signed_in(request: Request, db=Depends(get_db)):
    user = security.current_player(request, db)
    logs.set_player(user.game_id)
    return user


def start_session(response, db, user):
    security.set_session_cookies(response, security.make_access_token(user), security.make_refresh_token(db, user))


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/auth/register", status_code=201)
def register(body: RegisterBody, request: Request, db=Depends(get_db)):
    limits.take("register", client_ip(request))
    user = accounts.register(db, body.email, body.username, body.password, body.password_again)
    logs.set_player(user.game_id)
    logs.log_event("info", "registered")
    return player_view(user)


@app.post("/auth/login")
def login(body: LoginBody, request: Request, response: Response, db=Depends(get_db)):
    who = client_ip(request) + "|" + body.email.strip().lower()
    limits.take("login", who)
    user = accounts.login(db, body.email, body.password)
    limits.forget("login", who)
    logs.set_player(user.game_id)
    logs.log_event("info", "signed_in")
    start_session(response, db, user)
    return player_view(user)


@app.post("/auth/refresh")
def refresh(request: Request, response: Response, db=Depends(get_db)):
    user, new_refresh = security.rotate_refresh_token(db, request.cookies.get(security.REFRESH_COOKIE))
    security.set_session_cookies(response, security.make_access_token(user), new_refresh)
    return player_view(user)


@app.post("/auth/logout")
def logout(request: Request, response: Response, db=Depends(get_db)):
    security.end_session(db, request.cookies.get(security.REFRESH_COOKIE))
    security.clear_session_cookies(response)
    return {"message": "You are signed out."}


@app.post("/auth/logout-all")
def logout_everywhere(response: Response, user=Depends(signed_in), db=Depends(get_db)):
    security.revoke_player(db, user.id)
    security.clear_session_cookies(response)
    return {"message": "You are signed out on every device."}


@app.post("/auth/forgot")
def forgot(body: ForgotBody, request: Request, db=Depends(get_db)):
    limits.take("forgot", client_ip(request))
    accounts.request_reset(db, body.email)
    return {"message": FORGOT_REPLY}


@app.post("/auth/reset")
def reset(body: ResetBody, db=Depends(get_db)):
    if body.password != body.password_again:
        raise AccountError("The two passwords do not match.")
    accounts.reset_password(db, body.token, body.password)
    return {"message": RESET_DONE}


@app.get("/me")
def me(user=Depends(signed_in)):
    return player_view(user)


@app.post("/account/password")
def change_password(body: PasswordBody, user=Depends(signed_in), db=Depends(get_db)):
    accounts.change_password(db, user, body.current_password, body.password, body.password_again)
    return {"message": "Your password has been changed."}


@app.post("/account/username")
def change_username(body: UsernameBody, user=Depends(signed_in), db=Depends(get_db)):
    return player_view(accounts.change_username(db, user, body.current_password, body.username))


@app.post("/account/delete")
def delete_account(body: DeleteBody, response: Response, user=Depends(signed_in), db=Depends(get_db)):
    accounts.delete_account(db, user, body.password)
    results.CACHE.clear()
    security.clear_session_cookies(response)
    return {"message": "Your account and its data have been deleted."}


@app.get("/health/games")
async def games_health():
    return {game: ("running" if await proxy.health(game) else "not running") for game in proxy.SERVICES}


async def read_body(request):
    if request.method != "POST":
        return None
    raw = await request.body()
    if len(raw) > MAX_BODY_BYTES:
        raise HTTPException(413, "That request is too large.")
    if not raw:
        return {}
    try:
        return json.loads(raw)
    except ValueError:
        raise HTTPException(422, "Some fields are missing or in the wrong format.")


def check_game_path(game, path, method):
    accepted = proxy.allowed_method(game, path)
    if accepted is None:
        logs.log_event("warning", "path_refused", game=game, path=path)
        raise HTTPException(404, "Not found.")
    if method != accepted:
        logs.log_event("warning", "method_refused", game=game, path=path, method=method)
        raise HTTPException(405, "That action is not allowed here.", headers={"Allow": accepted})


@app.get("/games/{game}/{path:path}", name="game_read")
async def game_read(game: str, path: str, request: Request, user=Depends(signed_in), db=Depends(get_db)):
    return await relay_game_call(game, path, request, user, db)


@app.post("/games/{game}/{path:path}", name="game_write")
async def game_write(game: str, path: str, request: Request, user=Depends(signed_in), db=Depends(get_db)):
    return await relay_game_call(game, path, request, user, db)


async def relay_game_call(game, path, request, user, db):
    check_game_path(game, path, request.method)
    limits.take("action", user.id)
    if request.method == "POST":
        if path in NEW_GAME_PATHS:
            limits.take("new_game", user.id)
        limits.take_daily_model_action(user.id)
    body = await read_body(request)
    if request.method == "POST" and proxy.streams(game, path):
        return StreamingResponse(await proxy.open_stream(game, path, user.game_id, body),
                                 media_type="application/x-ndjson")
    status, reply = await proxy.exchange(game, path, request.method, user.game_id, body)
    finished = results.result_from(game, reply)
    if finished:
        if results.record_result(db, user.id, game, *finished):
            logs.log_event("info", "result_recorded", game=game, outcome=finished[1], points=finished[2])
    return JSONResponse(reply, status_code=status)


@app.get("/leaderboard/{game}")
def leaderboard(game: str, user=Depends(signed_in), db=Depends(get_db)):
    if game not in results.GAMES:
        raise HTTPException(404, "Not found.")
    limits.take("leaderboard", user.id)
    return results.board(db, game, user.id)
