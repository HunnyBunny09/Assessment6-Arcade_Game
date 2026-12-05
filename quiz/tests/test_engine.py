import pytest

import engine
import recorder
import rules
from engine import YOU, Game
from models import Answer, HostLine
from quiz_agents.agent import CONTESTANTS

PLAYERS = [YOU, *CONTESTANTS]
WRITER_MARK = "QUESTION WRITER"


def new_game(topic="Space"):
    game = Game(topic, PLAYERS)
    game.next_round()
    return game


def panel_says(choices, checker=None):
    def fake(public):
        answers = {name: Answer(choice=choice, reason="because") for name, choice in choices.items()}
        answers["fact_checker"] = Answer(choice=checker, reason="sure") if checker is not None else None
        answers["host"] = HostLine(line="Here we go!")
        return answers
    return fake


def test_round_shows_four_options_and_never_the_key():
    game = new_game()
    view = game.view()
    assert view["open"] is True and view["round"] == 1
    assert len(view["question"]["options"]) == 4
    assert set(view["question"]) == {"question", "options"}
    assert "correct" not in str(view) and "right_option" not in str(view)
    assert game.key in range(4)


def test_writer_runs_in_its_own_session_and_contestants_never_see_the_key(model_inputs):
    game = new_game()
    game.answer(YOU, 0)
    game.finish_round()
    writer = [text for text in model_inputs if WRITER_MARK in text]
    panel = [text for text in model_inputs if WRITER_MARK not in text]
    assert len(writer) == 1 and len(panel) == 5
    for text in panel:
        assert '"correct"' not in text
        assert "correct" not in text.lower()
        assert "question_writer" not in text


def test_contestants_do_not_see_each_other(model_inputs):
    game = new_game()
    game.finish_round()
    panel = [text for text in model_inputs if WRITER_MARK not in text]
    for text in panel:
        assert "Its dusty surface" not in text
        assert "Eyes on the board" not in text


def test_five_round_game_ends_with_the_right_scoreboard():
    game = Game("Space", PLAYERS)
    expected = {player: 0 for player in PLAYERS}
    for _ in range(rules.ROUNDS):
        game.next_round()
        key = game.key
        game.answer(YOU, key)
        result = game.finish_round()["results"][-1]
        assert result["right_option"] == key
        for player, choice in result["picks"].items():
            if result["status"] == "scored" and choice == key:
                expected[player] += rules.POINTS
    view = game.view()
    assert view["finished"] is True and view["round"] == rules.ROUNDS
    assert {row["player"]: row["points"] for row in view["scoreboard"]} == expected
    assert len(view["results"]) == rules.ROUNDS
    with pytest.raises(rules.BadMove):
        game.next_round()


def test_points_come_from_code_not_the_model(monkeypatch):
    game = new_game()
    key = game.key
    wrong = (key + 1) % 4
    monkeypatch.setattr(engine, "ask_panel", panel_says({"rookie": key, "professor": wrong, "joker": wrong}, key))
    game.answer(YOU, wrong)
    view = game.finish_round()
    points = {row["player"]: row["points"] for row in view["scoreboard"]}
    assert points == {"rookie": 10, "professor": 0, "joker": 0, YOU: 0}


def test_answer_after_the_timer_scores_zero(monkeypatch):
    game = new_game()
    key = game.key
    game.asked_at -= rules.ANSWER_SECONDS + rules.GRACE_SECONDS + 1
    with pytest.raises(rules.BadMove):
        game.answer(YOU, key)
    monkeypatch.setattr(engine, "ask_panel", panel_says({name: key for name in CONTESTANTS}, key))
    view = game.finish_round()
    points = {row["player"]: row["points"] for row in view["scoreboard"]}
    assert points[YOU] == 0
    assert points["professor"] == 10


def test_one_answer_per_round():
    game = new_game()
    game.answer(YOU, 1)
    with pytest.raises(rules.BadMove):
        game.answer(YOU, 2)
    assert game.answers[YOU] == 1


@pytest.mark.parametrize("choice", [-1, 4, "2", None, True])
def test_bad_choices_are_refused(choice):
    with pytest.raises(rules.BadMove):
        new_game().answer(YOU, choice)


def test_cannot_answer_once_the_round_is_closed():
    game = new_game()
    game.finish_round()
    with pytest.raises(rules.BadMove):
        game.answer(YOU, 0)


def test_disputed_question_gives_no_points(monkeypatch):
    game = new_game()
    key = game.key
    monkeypatch.setattr(engine, "ask_panel", panel_says({name: key for name in CONTESTANTS}, (key + 1) % 4))
    game.answer(YOU, key)
    view = game.finish_round()
    assert view["results"][-1]["status"] == "disputed"
    assert all(row["points"] == 0 for row in view["scoreboard"])


def test_panel_failure_skips_the_round_and_keeps_the_scoreboard(monkeypatch):
    game = new_game()
    game.answer(YOU, game.key)

    def broken(public):
        raise engine.ModelUnavailable("down")

    monkeypatch.setattr(engine, "ask_panel", broken)
    view = game.finish_round()
    assert view["results"][-1]["status"] == "skipped"
    assert all(row["points"] == 0 for row in view["scoreboard"])
    monkeypatch.undo()
    assert game.next_round()["round"] == 2


def test_unreadable_question_is_retried_then_fails(practice_answer):
    practice_answer(options=["only one"])
    game = Game("Space", PLAYERS)
    with pytest.raises(engine.ModelUnavailable):
        game.next_round()
    assert game.round == 0 and game.open is False
    assert len([c for c in recorder.CALLS if c["step"] == "write_question"]) == rules.QUESTION_TRIES


def test_every_model_run_is_recorded():
    game = new_game()
    game.finish_round()
    assert [c["step"] for c in recorder.CALLS] == ["write_question", "panel"]
