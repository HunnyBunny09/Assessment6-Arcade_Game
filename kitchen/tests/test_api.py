import os
import time

import pytest
from fastapi.testclient import TestClient

import main

SECRET = os.environ["INTERNAL_SECRET"]
NORMAL = {"ingredients": ["rice", "eggs", "spinach", "garlic", "onion"], "allergies": [], "servings": 2}


def headers(player="p1", secret=SECRET):
    return {"x-internal-secret": secret, "x-player-id": player}


@pytest.fixture
def client():
    with TestClient(main.app) as test_client:
        yield test_client


def finished(client, job_id, player="p1"):
    for _ in range(300):
        order = client.get(f"/orders/{job_id}", headers=headers(player)).json()
        if order["finished"]:
            return order
        time.sleep(0.1)
    raise AssertionError("order never finished")


def test_health(client):
    assert client.get("/health").json() == {"status": "ok", "game": "kitchen"}


def test_calls_without_the_gateway_secret_are_refused(client):
    assert client.post("/orders", json=NORMAL).status_code == 403
    assert client.post("/orders", json=NORMAL, headers=headers(secret="wrong")).status_code == 403


def test_order_is_accepted_then_served(client):
    response = client.post("/orders", json=NORMAL, headers=headers())
    assert response.status_code == 202
    order = finished(client, response.json()["id"])
    assert order["status"] == "served"
    assert response.headers["Cache-Control"] == "no-store"


def test_allergy_order_is_refused(client):
    body = {"ingredients": ["rice", "spinach"], "allergies": ["eggs"], "servings": 2}
    order = finished(client, client.post("/orders", json=body, headers=headers()).json()["id"])
    assert order["status"] == "refused" and order["dish"] is None


def test_bad_order_gets_a_clear_message(client):
    response = client.post("/orders", json={**NORMAL, "allergies": ["mango"]}, headers=headers())
    assert response.status_code == 400
    assert response.json()["code"] == "bad_order"


def test_another_players_order_is_not_found(client):
    job_id = client.post("/orders", json=NORMAL, headers=headers()).json()["id"]
    finished(client, job_id)
    assert client.get(f"/orders/{job_id}", headers=headers("p2")).status_code == 404


def test_malformed_requests_are_refused(client):
    assert client.post("/orders", json={"ingredients": []}, headers=headers()).status_code == 422
    assert client.get("/orders/not-an-order", headers=headers()).status_code == 422
