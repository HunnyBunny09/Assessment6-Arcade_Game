import json
from pathlib import Path

MYSTERY = Path(__file__).resolve().parent.parent
DATA = MYSTERY / "data"
ALLOWED_READERS = {"case.py"}


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def test_solution_has_exactly_killer_and_weapon():
    assert set(load("solution.json")) == {"killer", "weapon"}


def test_solution_points_at_real_ids():
    case = load("case.json")
    solution = load("solution.json")
    assert solution["killer"] in {s["id"] for s in case["suspects"]}
    assert solution["weapon"] in {w["id"] for w in case["weapons"]}


def test_only_case_py_mentions_the_solution_file():
    readers = set()
    for source in MYSTERY.rglob("*.py"):
        if ".venv" in source.parts or "tests" in source.parts:
            continue
        if "solution" in source.read_text(encoding="utf-8"):
            readers.add(source.name)
    assert readers <= ALLOWED_READERS
