import llm  # noqa: F401  (switches off CrewAI's own telemetry before anything else loads)
from typing import Annotated

from fastapi import Depends, FastAPI, Path
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

import jobs
import rules
import logs
import tracing
from arcade import from_gateway

JobId = Annotated[str, Path(pattern=r"^[0-9a-f]{32}$")]
ERROR_CODES = {400: "bad_order", 403: "forbidden", 404: "not_found", 409: "busy", 422: "invalid_input",
               500: "server_error"}

app = FastAPI(title="Fridge Wars")


def error(status, message):
    return JSONResponse({"code": ERROR_CODES.get(status, "error"), "message": message}, status_code=status)


@app.exception_handler(rules.BadOrder)
async def bad_order(request, exc):
    logs.log_event("warning", "rejected_input", game="kitchen", reason="bad_order")
    return error(400, str(exc))


@app.exception_handler(jobs.Busy)
async def busy(request, exc):
    logs.log_event("warning", "move_refused", game="kitchen", reason="already_cooking")
    return error(409, str(exc))


@app.exception_handler(jobs.NotFound)
async def not_found(request, exc):
    return error(404, str(exc))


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
tracing.start_tracing("kitchen")


class OrderBody(BaseModel):
    ingredients: list[Annotated[str, Field(max_length=60)]] = Field(min_length=1, max_length=30)
    allergies: list[Annotated[str, Field(max_length=30)]] = Field(default_factory=list, max_length=10)
    servings: int = 2


@app.get("/health")
def health():
    return {"status": "ok", "game": "kitchen"}


@app.post("/orders", status_code=202)
def new_order(body: OrderBody, player=Depends(from_gateway)):
    return jobs.start_job(player, body.ingredients, body.allergies, body.servings)


@app.get("/orders/{job_id}")
def get_order(job_id: JobId, player=Depends(from_gateway)):
    return jobs.get_job(job_id, player)
