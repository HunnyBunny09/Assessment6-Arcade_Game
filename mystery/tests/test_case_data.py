import json
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
CASE = json.loads((DATA / "case.json").read_text(encoding="utf-8"))
SUSPECT_FIELDS = {"id", "name", "role", "voice", "alibi", "knows", "hides"}


def all_ids():
    ids = [s["id"] for s in CASE["suspects"]]
    ids += [r["id"] for r in CASE["rooms"]]
    ids += [c["id"] for r in CASE["rooms"] for c in r["clues"]]
    ids += [w["id"] for w in CASE["weapons"]]
    return ids


def test_case_has_the_required_parts():
    assert set(CASE) >= {"title", "suspects", "rooms", "weapons"}


def test_exactly_five_suspects_with_every_field():
    assert len(CASE["suspects"]) == 5
    for suspect in CASE["suspects"]:
        assert set(suspect) == SUSPECT_FIELDS
        assert suspect["knows"] and suspect["hides"]


def test_exactly_four_rooms_and_six_clues():
    assert len(CASE["rooms"]) == 4
    clues = [c for r in CASE["rooms"] for c in r["clues"]]
    assert len(clues) == 6
    assert all(set(c) == {"id", "text"} for c in clues)


def test_several_weapons_to_choose_from():
    assert len(CASE["weapons"]) >= 3
    assert all(set(w) == {"id", "name"} for w in CASE["weapons"])


def test_every_id_is_unique():
    ids = all_ids()
    assert len(ids) == len(set(ids))


def test_public_case_never_names_the_answer():
    text = json.dumps(CASE).lower()
    for word in ["solution", "killer", "murderer", "guilty", "the culprit"]:
        assert word not in text
