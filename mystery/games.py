import sqlite3
import threading
import uuid
from pathlib import Path

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

import case
import graph
import guard
import llm
from arcade import setting

SAVES = Path(setting("MYSTERY_SAVES", str(Path(__file__).parent / "saves" / "mystery.sqlite")))
PLAYING = "playing"
ACTIONS = {"ask", "search", "files", "accuse", "compare"}
MODEL_ACTIONS = {"ask", "search", "files", "compare"}
STREAMED_NODES = {"interrogate", "compare"}


class BadMove(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


def clean_question(text):
    if isinstance(text, str) and len(guard.squeeze(text)) > case.MAX_QUESTION_LENGTH:
        raise BadMove(f"Keep your question to {case.MAX_QUESTION_LENGTH} characters or fewer.")
    try:
        return guard.clean_input(text, case.MAX_QUESTION_LENGTH)
    except guard.Rejected:
        raise BadMove("Type a question first.")


def known(table, item_id, kind):
    if not isinstance(item_id, str) or item_id not in table:
        raise BadMove(f"There is no such {kind} in this case.")
    return item_id


def checked_turn(values, turn):
    checked = turn_for(values, turn)
    if checked["action"] in MODEL_ACTIONS and not guard.within_budget(values.get("turns_used", 0),
                                                                      values.get("tokens_used", 0)):
        raise BadMove("This case has used up its investigation budget. Time to make your accusation.", 409)
    return checked


def turn_for(values, turn):
    action = turn.get("action")
    if action not in ACTIONS:
        raise BadMove("That is not something a detective can do here.")
    if values.get("status", PLAYING) != PLAYING:
        raise BadMove("This case is closed. Start a new game.", 409)
    left = case.MAX_QUESTIONS - values.get("questions_used", 0)
    if action == "ask":
        suspect = known(case.SUSPECTS, turn.get("suspect"), "suspect")
        if left < 1:
            raise BadMove("You have no questions left. Time to make your accusation.", 409)
        return {"action": action, "suspect": suspect, "question": clean_question(turn.get("question"))}
    if action == "compare":
        pair = turn.get("suspects")
        if not isinstance(pair, list) or len(pair) != 2 or len(set(map(str, pair))) != 2:
            raise BadMove("Choose two different suspects to compare.")
        pair = [known(case.SUSPECTS, suspect, "suspect") for suspect in pair]
        if left < 2:
            raise BadMove("Comparing uses two questions, and you do not have enough left.", 409)
        return {"action": action, "suspects": pair, "question": clean_question(turn.get("question"))}
    if action == "search":
        return {"action": action, "room": known(case.ROOMS, turn.get("room"), "room")}
    if action == "files":
        return {"action": action, "question": clean_question(turn.get("question"))}
    return {"action": action, "suspect": known(case.SUSPECTS, turn.get("suspect"), "suspect"),
            "weapon": known(case.WEAPONS, turn.get("weapon"), "weapon")}


def config(game_id):
    return {"configurable": {"thread_id": game_id}}


class Games:
    def __init__(self, path=SAVES):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.owners = sqlite3.connect(path, check_same_thread=False)
        self.owners.execute("pragma journal_mode=wal")
        self.owners.execute("create table if not exists mystery_games (game_id text primary key, owner text not null)")
        self.owners.commit()
        self.checkpoints = sqlite3.connect(path, check_same_thread=False)
        self.graph = graph.build_graph(SqliteSaver(self.checkpoints))
        self.guard = threading.Lock()
        self.locks = {}

    def close(self):
        self.owners.close()
        self.checkpoints.close()

    def lock_for(self, game_id):
        with self.guard:
            return self.locks.setdefault(game_id, threading.Lock())

    def owner_of(self, game_id):
        with self.guard:
            row = self.owners.execute("select owner from mystery_games where game_id = ?", (game_id,)).fetchone()
        return row[0] if row else None

    def check_owner(self, game_id, owner):
        if self.owner_of(game_id) != owner:
            raise BadMove("No such game.", 404)

    def snapshot(self, game_id):
        state = self.graph.get_state(config(game_id))
        pending = [item.value for task in state.tasks for item in task.interrupts]
        return state.values or {}, (pending[0] if pending else None)

    def create(self, owner):
        game_id = uuid.uuid4().hex
        with self.guard:
            self.owners.execute("insert into mystery_games (game_id, owner) values (?, ?)", (game_id, owner))
            self.owners.commit()
        return self.describe(game_id)

    def view(self, game_id, owner):
        self.check_owner(game_id, owner)
        return self.describe(game_id)

    def prepare(self, game_id, owner, turn):
        self.check_owner(game_id, owner)
        values, pending = self.snapshot(game_id)
        if pending:
            raise BadMove("Answer first: are you sure about your accusation?", 409)
        return checked_turn(values, turn)

    def play(self, game_id, owner, turn):
        with self.lock_for(game_id):
            turn = self.prepare(game_id, owner, turn)
            self.graph.invoke({"turn": turn}, config(game_id))
            return self.describe(game_id)

    def stream(self, game_id, owner, turn):
        self.prepare(game_id, owner, turn)

        def events():
            with self.lock_for(game_id):
                try:
                    ready = self.prepare(game_id, owner, turn)
                    for chunk, meta in self.graph.stream({"turn": ready}, config(game_id), stream_mode="messages"):
                        if meta.get("langgraph_node") in STREAMED_NODES:
                            text = llm.text_of(chunk)
                            if text:
                                yield {"type": "token", "text": text}
                except BadMove as error:
                    yield {"type": "error", "code": "bad_move", "message": error.message}
                    return
                except llm.ModelUnavailable as error:
                    yield {"type": "error", "code": "model_unavailable", "message": str(error)}
                    return
                yield {"type": "done", "game": self.describe(game_id)}

        return events()

    def answer(self, game_id, owner, confirmed):
        with self.lock_for(game_id):
            self.check_owner(game_id, owner)
            _, pending = self.snapshot(game_id)
            if not pending:
                raise BadMove("There is no accusation waiting for an answer.", 409)
            self.graph.invoke(Command(resume=confirmed is True), config(game_id))
            return self.describe(game_id)

    def describe(self, game_id):
        values, pending = self.snapshot(game_id)
        used = values.get("questions_used", 0)
        found = values.get("clues", [])
        return {
            "id": game_id,
            "title": case.PUBLIC["title"],
            "intro": case.PUBLIC["intro"],
            "status": values.get("status", PLAYING),
            "questions_used": used,
            "questions_left": max(0, case.MAX_QUESTIONS - used),
            "max_question_length": case.MAX_QUESTION_LENGTH,
            "history": [{"who": line["who"], "text": line["text"]} for line in values.get("history", [])],
            "clues": [{"id": clue_id, "text": text} for clue_id, text in zip(found, case.clue_texts(found))],
            "searched": values.get("searched", []),
            "suspects": [{"id": s["id"], "name": s["name"], "role": s["role"]} for s in case.SUSPECTS.values()],
            "rooms": [{"id": r["id"], "name": r["name"]} for r in case.ROOMS.values()],
            "weapons": [{"id": w["id"], "name": w["name"]} for w in case.WEAPONS.values()],
            "confirm": pending,
        }
