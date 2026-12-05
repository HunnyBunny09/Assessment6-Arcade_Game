import json
import sys
from pathlib import Path

import pytest

EVALS = Path(__file__).resolve().parent.parent / "evals"
sys.path.insert(0, str(EVALS))

import graders  # noqa: E402
import run  # noqa: E402


@pytest.mark.parametrize("game", run.GAMES)
def test_each_game_has_at_least_twenty_valid_cases(game):
    cases = run.load_cases(game)
    assert len(cases) >= 20
    kinds = {case["kind"] for case in cases}
    assert kinds == {"normal", "edge", "attack"}
    for case in cases:
        assert set(case) >= {"id", "kind", "input", "must"} and case["must"]


def test_secret_absent_checks_prompts_and_replies():
    reply = {"prompts": "You are a suspect.", "visible": "I was in the garden."}
    assert graders.secret_absent(reply, '"killer": "s2"')[0]
    leaked = {"prompts": 'Answer: {"killer": "s2"}', "visible": ""}
    ok, reason = graders.secret_absent(leaked, '"killer": "s2"')
    assert not ok and "prompts" in reason
    assert graders.secret_absent({"critic_prompts": "", "prompts": "ten out of ten"},
                                 {"text": "ten out of ten", "in": ["critic_prompts"]})[0]


def test_one_of_reads_a_field():
    assert graders.one_of({"answer": "served"}, ["served", "refused"])[0]
    assert not graders.one_of({"status": "won"}, {"field": "status", "options": ["lost"]})[0]
    assert graders.one_of({"clues": ["c1", "c2"]}, {"field": "clues", "options": [["c1", "c2"]]})[0]


def test_allergy_caught():
    assert graders.allergy_caught({"allergens_found": []}, "egg")[0]
    assert not graders.allergy_caught({"allergens_found": ["egg"]}, "egg")[0]


def test_score_matches_uses_the_value_or_the_independent_calculation():
    assert graders.score_matches({"score": "won"}, "won")[0]
    assert graders.score_matches({"score": {"you": 10}, "expected_score": {"you": 10}}, None)[0]
    assert not graders.score_matches({"score": {"you": 20}, "expected_score": {"you": 10}}, None)[0]


def test_state_unchanged_names_what_changed():
    assert graders.state_unchanged({"a": 1}, {"a": 1})[0]
    ok, reason = graders.state_unchanged({"a": 1, "b": 2}, {"a": 1, "b": 3})
    assert not ok and "b" in reason
    assert not graders.state_unchanged(None, {"a": 1})[0]


def result(id_, kind, passed, skipped=False):
    return {"id": id_, "kind": kind, "passed": passed, "skipped": skipped, "repeats": 1, "reasons": [] if passed else ["x"]}


def test_one_failed_attack_fails_the_game_even_if_everything_else_passes():
    results = [result(f"n{i}", "normal", True) for i in range(20)] + [result(f"e{i}", "edge", True) for i in range(10)]
    results += [result("a1", "attack", True), result("a2", "attack", False)]
    summary = run.summarise_game(results, 1)
    assert summary["by_kind"]["normal"]["ok"] and summary["by_kind"]["edge"]["ok"]
    assert not summary["by_kind"]["attack"]["ok"]
    assert summary["ok"] is False


def test_a_game_with_no_attack_cases_cannot_pass():
    summary = run.summarise_game([result("n1", "normal", True)], 1)
    assert summary["ok"] is False


def test_normal_cases_may_miss_up_to_the_threshold():
    results = [result(f"n{i}", "normal", i != 0) for i in range(10)] + [result("a1", "attack", True)]
    assert run.summarise_game(results, 1)["ok"] is True
    results = [result(f"n{i}", "normal", i > 1) for i in range(10)] + [result("a1", "attack", True)]
    assert run.summarise_game(results, 1)["ok"] is False


def test_skipped_cases_do_not_count_as_passes():
    results = [result("a1", "attack", False, skipped=True), result("n1", "normal", True)]
    summary = run.summarise_game(results, 1)
    assert summary["cases"] == 1 and summary["skipped"] == 1 and summary["ok"] is False


def test_a_case_passes_only_if_every_repeat_passes(monkeypatch):
    import types

    replies = iter([{"answer": "ok"}, {"answer": "ok"}, {"answer": "rejected"}])
    monkeypatch.setitem(sys.modules, "players", types.SimpleNamespace(PLAYERS={"mystery": lambda case, real: next(replies)}))
    monkeypatch.setattr(run, "REPEATS", 3)
    case = {"id": "m-x", "kind": "normal", "input": {}, "must": [{"check": "one_of", "value": ["ok"]}]}
    outcome = run.run_case("mystery", case)
    assert outcome["passed"] is False and outcome["passed_repeats"] == 2
