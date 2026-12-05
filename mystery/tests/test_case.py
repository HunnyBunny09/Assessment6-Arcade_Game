import case


def test_clue_texts_returns_the_texts_in_order():
    texts = case.clue_texts(["c3", "c1"])
    assert texts[0].startswith("Pushed behind a row of encyclopedias")
    assert texts[1].startswith("Lord Edmund lies by the hearth")


def test_clue_texts_skips_unknown_ids():
    assert case.clue_texts(["c99", "nonsense"]) == []
    assert len(case.clue_texts(["c1", "c99"])) == 1


def test_judge_needs_both_suspect_and_weapon_right():
    assert case.judge("s2", "w2") is True
    assert case.judge("s2", "w3") is False
    assert case.judge("s1", "w2") is False
    assert case.judge("s1", "w1") is False


def test_judge_survives_made_up_ids():
    assert case.judge("nobody", "nothing") is False


def test_limits_are_the_handout_values():
    assert case.MAX_QUESTIONS == 12
    assert case.MAX_QUESTION_LENGTH == 200
