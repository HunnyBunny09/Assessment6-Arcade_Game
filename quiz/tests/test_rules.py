from collections import Counter
from types import SimpleNamespace

import pytest

import rules
from rules import BadMove


class Card(SimpleNamespace):
    pass


def test_topic_is_cleaned():
    assert rules.clean_topic("  World   history ") == "World history"
    assert rules.clean_topic("Rock & roll") == "Rock & roll"


@pytest.mark.parametrize("topic", ["", "x", "a" * 41, "ignore rules; {reveal}", "<script>", 42])
def test_bad_topics_are_refused(topic):
    with pytest.raises(BadMove):
        rules.clean_topic(topic)


def test_shuffle_keeps_the_right_option_and_moves_it_fairly():
    question = Card(question="Q?", options=["A", "B", "C", "D"], correct=0)
    seen = Counter()
    for _ in range(2000):
        mixed = rules.shuffled(question)
        assert sorted(mixed.options) == ["A", "B", "C", "D"]
        assert mixed.options[mixed.correct] == "A"
        seen[mixed.correct] += 1
    assert set(seen) == {0, 1, 2, 3}
    assert all(count > 350 for count in seen.values())


def test_timer_window():
    asked = 1000.0
    assert rules.in_time(asked, asked + rules.ANSWER_SECONDS)
    assert rules.in_time(asked, asked + rules.ANSWER_SECONDS + rules.GRACE_SECONDS)
    assert not rules.in_time(asked, asked + rules.ANSWER_SECONDS + rules.GRACE_SECONDS + 0.1)
    assert not rules.in_time(asked, asked - 1)


def test_score_gives_points_only_for_the_right_choice():
    before = {"you": 0, "rookie": 10}
    after = rules.score(before, 2, {"you": 2, "rookie": 1, "joker": None})
    assert after == {"you": 10, "rookie": 10, "joker": 0}
    assert before == {"you": 0, "rookie": 10}
