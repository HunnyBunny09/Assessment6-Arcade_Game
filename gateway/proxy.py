import json
import re

import httpx

import logs
from fastapi import HTTPException

from arcade import setting

SERVICES = {
    "mystery": "http://127.0.0.1:8301",
    "kitchen": "http://127.0.0.1:8302",
    "quiz": "http://127.0.0.1:8303",
}
INTERNAL_SECRET = setting("INTERNAL_SECRET")
TIMEOUT_SECONDS = 60
HEALTH_TIMEOUT_SECONDS = 2
# Every path a player may reach, with the one HTTP method each path accepts.
ALLOWED_PATHS = {
    "mystery": {"games": "POST", "games/{id}": "GET", "games/{id}/ask": "POST", "games/{id}/compare": "POST",
                "games/{id}/search": "POST", "games/{id}/files": "POST", "games/{id}/accuse": "POST",
                "games/{id}/confirm": "POST"},
    "kitchen": {"orders": "POST", "orders/{id}": "GET"},
    "quiz": {"games": "POST", "games/{id}": "GET", "games/{id}/answer": "POST", "games/{id}/next": "POST"},
}
STREAMED_PATHS = {"mystery": {"games/{id}/ask": "POST", "games/{id}/compare": "POST"}}
ID_PATTERN = "[0-9a-f]{32}"
PASSED_ON = {400, 404, 409, 422, 429, 503}
TRANSPORT = None


def pattern(path):
    return re.compile(re.escape(path).replace(re.escape("{id}"), ID_PATTERN))


def methods_for(table, game, path):
    """The method the path accepts, or None when the path is not on the list."""
    for allowed_path, method in table.get(game, {}).items():
        if pattern(allowed_path).fullmatch(path):
            return method
    return None


def matches(table, game, path):
    return methods_for(table, game, path) is not None


def allowed(game, path):
    return game in SERVICES and matches(ALLOWED_PATHS, game, path)


def allowed_method(game, path):
    """The one method this path accepts (for the Allow header), or None for an unknown path."""
    return methods_for(ALLOWED_PATHS, game, path) if game in SERVICES else None


def streams(game, path):
    return matches(STREAMED_PATHS, game, path)


def headers(player):
    sent = {"x-internal-secret": INTERNAL_SECRET, "x-player-id": str(player)}
    request_id = logs.current_request_id()
    if request_id:
        sent["x-request-id"] = request_id
    return sent


def client(game, timeout=TIMEOUT_SECONDS):
    return httpx.AsyncClient(base_url=SERVICES[game], timeout=timeout, transport=TRANSPORT)


def failure(response):
    try:
        message = response.json().get("message")
    except (ValueError, AttributeError):
        message = None
    if response.status_code in PASSED_ON and isinstance(message, str):
        return HTTPException(response.status_code, message[:300])
    return HTTPException(502, "The game had a problem. Please try again.")


def not_running():
    return HTTPException(503, "This game is not running right now. Please try again later.")


def too_slow():
    return HTTPException(504, "The game is taking too long to answer. Please try again.")


async def forward(game, path, method, player, body):
    status, data = await exchange(game, path, method, player, body)
    return data


async def exchange(game, path, method, player, body):
    if not allowed(game, path):
        raise HTTPException(404, "Not found.")
    try:
        async with client(game) as http:
            response = await http.request(method, "/" + path, json=body if method == "POST" else None,
                                          headers=headers(player))
    except httpx.TimeoutException:
        raise too_slow()
    except httpx.HTTPError:
        raise not_running()
    if response.status_code >= 400:
        raise failure(response)
    try:
        return response.status_code, response.json()
    except ValueError:
        raise HTTPException(502, "The game had a problem. Please try again.")


async def open_stream(game, path, player, body):
    if not allowed(game, path):
        raise HTTPException(404, "Not found.")
    http = client(game)
    try:
        response = await http.send(http.build_request("POST", "/" + path, json=body, headers=headers(player)),
                                   stream=True)
    except httpx.TimeoutException:
        await http.aclose()
        raise too_slow()
    except httpx.HTTPError:
        await http.aclose()
        raise not_running()
    if response.status_code >= 400:
        await response.aread()
        await response.aclose()
        await http.aclose()
        raise failure(response)

    async def lines():
        try:
            async for line in response.aiter_lines():
                if line.strip():
                    yield line + "\n"
        except httpx.HTTPError:
            yield json.dumps({"type": "error", "code": "game_unavailable",
                              "message": "The game stopped answering. Please try again."}) + "\n"
        finally:
            await response.aclose()
            await http.aclose()

    return lines()


async def health(game):
    try:
        async with client(game, HEALTH_TIMEOUT_SECONDS) as http:
            response = await http.get("/health")
        return response.status_code == 200
    except httpx.HTTPError:
        return False
