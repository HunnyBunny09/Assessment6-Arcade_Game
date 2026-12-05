import threading
import time
from typing import Annotated

from fastapi import Depends, FastAPI, Path
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

import engine
import rules
import logs
import tracing
from arcade import from_gateway
from quiz_agents.agent import CONTESTANTS

GameId = Annotated[str, Path(pattern=r"^[0-9a-f]{32}$")]
ERROR_CODES = {400: "bad_move", 403: "forbidden", 404: "not_found", 409: "not_allowed_now", 422: "invalid_input",
               500: "server_error", 503: "model_unavailable"}

app = FastAPI(title="Quiz Showdown")
GAMES = {}
LOCKS = {}
GUARD = threading.Lock()


class NotFound(Exception):
    pass


def error(status, message):
    return JSONResponse({"code": ERROR_CODES.get(status, "error"), "message": message}, status_code=status)


@app.exception_handler(rules.BadMove)
async def bad_move(request, exc):
    logs.log_event("warning", "move_refused", status=exc.status, reason=exc.message)
    return error(exc.status, exc.message)


@app.exception_handler(engine.ModelUnavailable)
async def model_unavailable(request, exc):
    logs.log_event("error", "model_unavailable", game="quiz")
    return error(503, str(exc))


@app.exception_handler(NotFound)
async def not_found(request, exc):
    return error(404, "No such game.")


@app.exception_handler(RequestValidationError)
async def invalid_input(request, exc):
    logs.log_event("warning", "rejected_input", path=request.url.path, reason="wrong_shape")
    return error(422, "Some fields are missing or in the wrong format.")


@app.exception_handler(StarletteHTTPException)
async def http_error(request, exc):
    if exc.status_code == 403:
        logs.log_event("warning", "not_from_gateway", path=request.url.path)
    return error(exc.status_code, exc.detail if isinstance(exc.detail, str) else "Request failed.")


@app.exception_handler(Exception)
async def server_error(request, exc):
    logs.log_event("error", "server_error", path=request.url.path, error_type=type(exc).__name__)
    return error(500, "Something went wrong. Please try again.")


@app.middleware("http")
async def no_store(request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


logs.add_request_logging(app, read_player=True)
tracing.start_tracing("quiz")


class NewGameBody(BaseModel):
    topic: str = Field(max_length=60)


class AnswerBody(BaseModel):
    choice: int = Field(ge=0, le=3)


def owned(game_id, player):
    with GUARD:
        entry = GAMES.get(game_id)
        lock = LOCKS.get(game_id)
    if entry is None or entry["owner"] != player:
        raise NotFound()
    return entry["game"], lock


def close_if_late(game):
    if game.open and not rules.in_time(game.asked_at, time.time()):
        game.finish_round()


@app.get("/health")
def health():
    return {"status": "ok", "game": "quiz"}


@app.post("/games", status_code=201)
def new_game(body: NewGameBody, player=Depends(from_gateway)):
    game = engine.Game(body.topic, [engine.YOU, *CONTESTANTS])
    view = game.next_round()
    with GUARD:
        GAMES[game.id] = {"owner": player, "game": game}
        LOCKS[game.id] = threading.Lock()
    return view


@app.get("/games/{game_id}")
def get_game(game_id: GameId, player=Depends(from_gateway)):
    game, lock = owned(game_id, player)
    with lock:
        close_if_late(game)
        return game.view()


@app.post("/games/{game_id}/answer")
def answer(body: AnswerBody, game_id: GameId, player=Depends(from_gateway)):
    game, lock = owned(game_id, player)
    with lock:
        try:
            game.answer(engine.YOU, body.choice)
        except rules.BadMove:
            close_if_late(game)
            raise
        return game.finish_round()


@app.post("/games/{game_id}/next")
def next_round(game_id: GameId, player=Depends(from_gateway)):
    game, lock = owned(game_id, player)
    with lock:
        close_if_late(game)
        return game.next_round()
