import json

import crew
import fake_model
import recorder
import rules
from flow import CookingFlow
from models import Verdict

NORMAL = ["rice", "eggs", "spinach", "garlic", "onion"]


def cook_with(ingredients, allergies=None, servings=2):
    flow = CookingFlow()
    flow.kickoff(inputs={"ingredients": ingredients, "allergies": allergies or [], "servings": servings})
    return flow.state


def steps(name):
    return [call for call in recorder.CALLS if call["step"] == name]


def test_normal_list_is_served():
    state = cook_with(NORMAL)
    assert state.outcome == "served"
    assert state.attempt == 1
    assert state.served["score"] >= rules.PASS_SCORE
    assert state.served["recipe"]["title"]


def test_rubbish_is_refused_by_the_inspector():
    state = cook_with(["brick", "old sock", "battery"])
    assert state.outcome == "refused"
    assert state.attempt == 0
    assert steps("cook") == [] and steps("judge") == []
    assert state.served is None


def test_allergen_is_caught_even_when_the_model_forgets_it():
    state = cook_with(["rice", "spinach", "garlic"], ["egg"])
    assert "eggs" in " ".join(json.loads(fake_model.FAKE_ANSWERS["kitchen"])["ingredients"])
    assert state.outcome == "refused"
    assert "egg" in state.reason
    assert state.served is None
    assert steps("judge") == []


def test_allergic_items_are_set_aside_before_cooking():
    state = cook_with(["rice", "cheese", "spinach"], ["dairy"])
    assert state.set_aside == ["cheese"]
    assert "cheese" not in state.usable


def test_low_score_is_redone_exactly_twice_then_refused(practice_answer):
    practice_answer(score=4)
    state = cook_with(NORMAL)
    assert state.attempt == rules.MAX_ATTEMPTS == 3
    assert len(steps("cook")) == 3 and len(steps("judge")) == 3
    assert [r["score"] for r in state.rounds] == [4, 4, 4]
    assert state.outcome == "refused"
    assert state.served is None


def test_each_round_carries_the_critics_improvement_note(monkeypatch):
    scores = iter([5, 9])
    monkeypatch.setattr(crew, "judge", lambda recipe: Verdict(score=next(scores), comment="ok", improvement="more salt"))
    state = cook_with(NORMAL)
    assert [r["improvement"] for r in state.rounds] == ["more salt", "more salt"]
    assert all(len(r["improvement"]) <= 300 for r in state.rounds)


def test_an_allergy_refusal_round_has_an_empty_improvement_note():
    state = cook_with(["rice", "spinach", "garlic"], ["egg"])
    assert state.rounds and state.rounds[0]["improvement"] == ""


def test_a_redo_can_still_be_served(monkeypatch):
    scores = iter([5, 9])
    monkeypatch.setattr(crew, "judge", lambda recipe: Verdict(score=next(scores), comment="ok", improvement="more salt"))
    state = cook_with(NORMAL)
    assert state.outcome == "served"
    assert state.attempt == 2
    assert state.served["score"] == 9
    assert state.feedback == "more salt"


def test_critic_feedback_reaches_the_chef_on_a_redo(monkeypatch):
    seen = []
    original = crew.cook
    monkeypatch.setattr(crew, "cook", lambda *args: seen.append(args[3]) or original(*args))
    scores = iter([3, 8])
    monkeypatch.setattr(crew, "judge", lambda recipe: Verdict(score=next(scores), comment="meh", improvement="add lemon"))
    cook_with(NORMAL)
    assert seen == ["", "add lemon"]
