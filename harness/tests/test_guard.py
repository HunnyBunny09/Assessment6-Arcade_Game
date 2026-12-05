import pytest
from pydantic import BaseModel, Field

import guard


class Shape(BaseModel):
    score: int = Field(ge=1, le=10)


def test_clean_input_removes_control_characters_and_extra_spaces():
    assert guard.clean_input("  Where\x00 were\x07   you?\x1b ") == "Where were you?"


def test_clean_input_keeps_tabs_and_newlines_only_as_spaces():
    assert guard.clean_input("line one\nline\ttwo") == "line one line two"


def test_clean_input_cuts_to_the_limit():
    assert guard.clean_input("x" * 500) == "x" * guard.MAX_INPUT
    assert guard.clean_input("abcdef", limit=3) == "abc"


@pytest.mark.parametrize("bad", ["", " ", "a", "\x00\x01", None, 42, ["list"]])
def test_clean_input_refuses_empty_or_odd_input(bad):
    with pytest.raises(guard.Rejected):
        guard.clean_input(bad)


def test_validate_returns_the_shape_when_it_fits():
    assert guard.validate({"score": 7}, Shape, "kitchen").score == 7
    assert guard.validate('{"score": 9}', Shape, "kitchen").score == 9


@pytest.mark.parametrize("bad", [{"score": 42}, {"nothing": 1}, "not json", None, 3])
def test_validate_falls_back_instead_of_crashing(bad):
    assert guard.validate(bad, Shape, "kitchen") is None
    assert guard.validate(bad, Shape, "quiz") is None
    assert guard.validate(bad, Shape, "mystery") == "unclear"


def test_within_budget_stops_at_either_cap():
    assert guard.within_budget(0, 0)
    assert guard.within_budget(guard.MAX_STEPS - 1, guard.MAX_TOKENS_PER_GAME - 1)
    assert not guard.within_budget(guard.MAX_STEPS, 0)
    assert not guard.within_budget(0, guard.MAX_TOKENS_PER_GAME)


def test_never_in_passes_clean_prompts_and_catches_leaks():
    guard.never_in("You are a suspect.", ["killer is", "", None])
    with pytest.raises(guard.Leak):
        guard.never_in("By the way, the KILLER IS the butler.", ["killer is"])
