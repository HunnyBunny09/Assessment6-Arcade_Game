import json
from pathlib import Path

DATA = Path(__file__).parent / "data"
MAX_QUESTIONS = 12
MAX_QUESTION_LENGTH = 200

PUBLIC = json.loads((DATA / "case.json").read_text(encoding="utf-8"))
SUSPECTS = {s["id"]: s for s in PUBLIC["suspects"]}
ROOMS = {r["id"]: r for r in PUBLIC["rooms"]}
WEAPONS = {w["id"]: w for w in PUBLIC["weapons"]}


def clue_texts(clue_ids):
    texts = {clue["id"]: clue["text"] for room in ROOMS.values() for clue in room["clues"]}
    return [texts[clue_id] for clue_id in clue_ids if clue_id in texts]


def judge(suspect_id, weapon_id):
    answer = json.loads((DATA / "solution.json").read_text(encoding="utf-8"))
    return suspect_id == answer["killer"] and weapon_id == answer["weapon"]
