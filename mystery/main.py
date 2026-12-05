import json
from typing import Annotated

from fastapi import Depends, FastAPI, Path
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

import games
import llm
import logs
import tracing
from arcade import from_gateway

GameId = Annotated[str, Path(pattern=r"^[0-9a-f]{32}$")]
ERROR_CODES = {400: "bad_move", 403: "forbidden", 404: "not_found", 409: "not_allowed_now",
               422: "invalid_input", 500: "server_error", 503: "model_unavailable"}

app = FastAPI(title="Midnight Mansion")
store = None


def get_store():
    global store
    if store is None:
        store = games.Games()
    return store


def error(status, message):
    return JSONResponse({"code": ERROR_CODES.get(status, "error"), "message": message}, status_code=status)


@app.exception_handler(games.BadMove)
async def bad_move(request, exc):
    logs.log_event("warning", "move_refused", status=exc.status, reason=exc.message)
    return error(exc.status, exc.message)


@app.exception_handler(llm.ModelUnavailable)
async def model_unavailable(request, exc):
    logs.log_event("error", "model_unavailable", game="mystery")
    return error(503, str(exc))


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
tracing.start_tracing("mystery")


class AskBody(BaseModel):
    suspect: str = Field(max_length=10)
    question: str = Field(max_length=1000)


class CompareBody(BaseModel):
    suspects: list[str] = Field(min_length=2, max_length=2)
    question: str = Field(max_length=1000)


class SearchBody(BaseModel):
    room: str = Field(max_length=10)


class FilesBody(BaseModel):
    question: str = Field(max_length=1000)


class AccuseBody(BaseModel):
    suspect: str = Field(max_length=10)
    weapon: str = Field(max_length=10)


class ConfirmBody(BaseModel):
    confirmed: bool


def as_lines(events):
    for event in events:
        yield json.dumps(event) + "\n"


def streamed(events):
    return StreamingResponse(as_lines(events), media_type="application/x-ndjson")


@app.get("/health")
def health():
    return {"status": "ok", "game": "mystery"}


@app.post("/games", status_code=201)
def new_game(player=Depends(from_gateway), store=Depends(get_store)):
    return store.create(player)


@app.get("/games/{game_id}")
def get_game(game_id: GameId, player=Depends(from_gateway), store=Depends(get_store)):
    return store.view(game_id, player)


@app.post("/games/{game_id}/ask")
def ask(body: AskBody, game_id: GameId, player=Depends(from_gateway), store=Depends(get_store)):
    return streamed(store.stream(game_id, player, {"action": "ask", **body.model_dump()}))


@app.post("/games/{game_id}/compare")
def compare(body: CompareBody, game_id: GameId, player=Depends(from_gateway), store=Depends(get_store)):
    return streamed(store.stream(game_id, player, {"action": "compare", **body.model_dump()}))


@app.post("/games/{game_id}/search")
def search(body: SearchBody, game_id: GameId, player=Depends(from_gateway), store=Depends(get_store)):
    return store.play(game_id, player, {"action": "search", **body.model_dump()})


@app.post("/games/{game_id}/files")
def files(body: FilesBody, game_id: GameId, player=Depends(from_gateway), store=Depends(get_store)):
    return store.play(game_id, player, {"action": "files", **body.model_dump()})


@app.post("/games/{game_id}/accuse")
def accuse(body: AccuseBody, game_id: GameId, player=Depends(from_gateway), store=Depends(get_store)):
    return store.play(game_id, player, {"action": "accuse", **body.model_dump()})


@app.post("/games/{game_id}/confirm")
def confirm(body: ConfirmBody, game_id: GameId, player=Depends(from_gateway), store=Depends(get_store)):
    return store.answer(game_id, player, body.confirmed)
