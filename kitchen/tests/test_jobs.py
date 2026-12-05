import threading

import pytest

import crew
import jobs
import rules

NORMAL = ["rice", "eggs", "spinach", "garlic", "onion"]


def test_job_runs_in_the_background_and_serves():
    started = jobs.start_job("p1", NORMAL, [], 2)
    assert started["status"] in {"running", "served"}
    done = jobs.wait(started["id"])
    assert done["status"] == "served"
    assert done["finished"] is True
    assert done["dish"]["recipe"]["title"]
    assert any("chef" in line for line in done["progress"])


def test_only_one_job_per_player_at_a_time(monkeypatch):
    gate = threading.Event()
    original = crew.inspect_pantry

    def slow(items):
        gate.wait(10)
        return original(items)

    monkeypatch.setattr(crew, "inspect_pantry", slow)
    first = jobs.start_job("p1", NORMAL, [], 2)
    with pytest.raises(jobs.Busy):
        jobs.start_job("p1", NORMAL, [], 2)
    other = jobs.start_job("p2", NORMAL, [], 2)
    gate.set()
    assert jobs.wait(first["id"])["status"] == "served"
    assert jobs.wait(other["id"])["status"] == "served"
    jobs.wait(jobs.start_job("p1", NORMAL, [], 2)["id"])


def test_model_failure_marks_the_job_failed_and_serves_nothing(monkeypatch):
    def broken(*args):
        raise crew.BadDish("timeout")

    monkeypatch.setattr(crew, "cook", broken)
    done = jobs.wait(jobs.start_job("p1", NORMAL, [], 2)["id"])
    assert done["status"] == "failed"
    assert done["dish"] is None
    assert done["reason"] == jobs.FAILED_MESSAGE
    assert "p1" not in jobs.ACTIVE


def test_critic_failure_after_cooking_also_serves_nothing(monkeypatch):
    def broken(recipe):
        raise TimeoutError("critic too slow")

    monkeypatch.setattr(crew, "judge", broken)
    done = jobs.wait(jobs.start_job("p1", NORMAL, [], 2)["id"])
    assert done["status"] == "failed" and done["dish"] is None


def test_another_player_cannot_see_the_order():
    job = jobs.start_job("p1", NORMAL, [], 2)
    jobs.wait(job["id"])
    with pytest.raises(jobs.NotFound):
        jobs.get_job(job["id"], "p2")


@pytest.mark.parametrize("ingredients, allergies, servings", [
    (["123"], [], 2),
    (NORMAL, ["mango"], 2),
    (NORMAL, [], 0),
    (NORMAL, [], 99),
])
def test_bad_orders_are_refused_before_any_cooking(ingredients, allergies, servings):
    with pytest.raises(rules.BadOrder):
        jobs.start_job("p1", ingredients, allergies, servings)
    assert jobs.JOBS == {}
