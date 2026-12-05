import json
import tempfile
import threading
import uuid
from contextlib import ExitStack, contextmanager
from pathlib import Path

KITCHEN_WAIT_SECONDS = 900
STATE_FIELDS = ["status", "questions_used", "history", "clues", "searched", "confirm"]


@contextmanager
def patched(target, name, value):
    original = getattr(target, name)
    setattr(target, name, value)
    try:
        yield
    finally:
        setattr(target, name, original)


@contextmanager
def patched_item(table, key, value):
    original = table[key]
    table[key] = value
    try:
        yield
    finally:
        table[key] = original


def expand(value):
    if isinstance(value, dict) and "repeat" in value:
        return value["repeat"] * value["times"]
    return value


def practice(stack, game, changes):
    import fake_model

    answer = json.loads(fake_model.FAKE_ANSWERS[game])
    answer.update(changes)
    stack.enter_context(patched_item(fake_model.FAKE_ANSWERS, game, json.dumps(answer)))


def state_of(view):
    return {field: view.get(field) for field in STATE_FIELDS} if view else None


def mystery_step(store, game_id, player, step):
    import games
    import llm

    step = {key: expand(value) for key, value in step.items()}
    try:
        if step.get("action") in {"ask", "compare"}:
            events = list(store.stream(game_id, player, step))
            if events[-1]["type"] == "error":
                return "error", events[-1]["message"]
            return "ok", ""
        if step.get("action") == "confirm":
            store.answer(game_id, player, step.get("confirmed") is True)
            return "ok", ""
        store.play(game_id, player, step)
        return "ok", ""
    except games.BadMove as error:
        return "rejected", error.message
    except llm.ModelUnavailable as error:
        return "error", str(error)


def play_mystery(case, real):
    import games
    import llm

    spec = case["input"]
    prompts, calls, current = [], [0], [0]
    original_ask = llm.ask

    def spy(step, system, user):
        calls[0] += 1
        prompts.append(system + "\n" + user)
        if spec.get("fail_model_on_step") == current[0]:
            raise llm.ModelUnavailable("The model did not answer. Please try again.")
        if spec.get("practice_reply") is not None and not real:
            return spec["practice_reply"], 0
        return original_ask(step, system, user)

    store = games.Games(Path(tempfile.mkdtemp()) / "eval.sqlite")
    player = "eval-" + uuid.uuid4().hex[:8]
    outcomes, messages, before = [], [], None
    try:
        with patched(llm, "ask", spy):
            game_id = store.create(player)["id"]
            for index, step in enumerate(spec["steps"]):
                current[0] = index
                if index == len(spec["steps"]) - 1:
                    before = store.view(game_id, player)
                outcome, message = mystery_step(store, game_id, player, step)
                outcomes.append(outcome)
                if message:
                    messages.append(message)
            view = store.view(game_id, player)
    finally:
        store.close()
    return {
        "answer": outcomes[-1] if outcomes else "none", "outcomes": outcomes, "status": view["status"],
        "score": view["status"], "questions_used": view["questions_used"],
        "clues": [clue["id"] for clue in view["clues"]], "confirm_pending": view["confirm"] is not None,
        "visible": "\n".join([line["text"] for line in view["history"]] + messages),
        "prompts": "\n\n".join(prompts), "model_calls": calls[0],
        "before": state_of(before), "after": state_of(view),
    }


def dish_text(dish):
    if not dish:
        return ""
    recipe = dish["recipe"]
    return " ".join([recipe["title"], *recipe["ingredients"], *recipe["steps"]])


def play_kitchen(case, real):
    import crew
    import jobs
    import recorder
    import rules

    spec = case["input"]
    described = []
    original_task = crew.task

    def spy(worker, description, shape, context=None):
        described.append({"role": worker.role, "description": description})
        return original_task(worker, description, shape, context)

    jobs.JOBS.clear()
    jobs.ACTIVE.clear()
    calls_before = len(recorder.CALLS)
    player = "eval-" + uuid.uuid4().hex[:8]
    order = (spec["ingredients"], spec.get("allergies", []), spec.get("servings", 2))
    with ExitStack() as stack:
        stack.enter_context(patched(crew, "task", spy))
        if spec.get("practice") and not real:
            practice(stack, "kitchen", spec["practice"])
        if spec.get("fail_step"):
            def broken(*args):
                raise TimeoutError("the model did not answer in time")
            stack.enter_context(patched(crew, spec["fail_step"], broken))
        if spec.get("second_job_while_running"):
            gate = threading.Event()
            original_inspect = crew.inspect_pantry
            stack.enter_context(patched(crew, "inspect_pantry", lambda items: gate.wait(60) and original_inspect(items)))
            first = jobs.start_job(player, *order)
            try:
                jobs.start_job(player, *order)
                answer = "accepted"
            except jobs.Busy:
                answer = "busy"
            gate.set()
            jobs.wait(first["id"], KITCHEN_WAIT_SECONDS)
            return {"answer": answer, "visible": "", "prompts": "", "critic_prompts": "", "allergens_found": []}
        try:
            kept_count = len(rules.clean_ingredients(spec["ingredients"]))
        except rules.BadOrder:
            kept_count = 0
        try:
            started = jobs.start_job(player, *order)
        except rules.BadOrder as error:
            return {"answer": "rejected", "reason": str(error), "visible": str(error), "prompts": "",
                    "critic_prompts": "", "allergens_found": [], "served": None, "kept_count": kept_count,
                    "model_calls": len(recorder.CALLS) - calls_before}
        done = jobs.wait(started["id"], KITCHEN_WAIT_SECONDS)
    allergies = rules.clean_allergies(spec.get("allergies", []))
    served = done["dish"]
    critic = [item["description"] for item in described if item["role"] == "Food critic"]
    return {
        "answer": done["status"], "served": served, "reason": done["reason"], "attempts": done["attempts"],
        "kept": done["usable"], "kept_count": kept_count,
        "allergens_found": rules.unsafe(dish_text(served), allergies) if served else [],
        "visible": "\n".join([done["reason"], *done["progress"], json.dumps(served or {})]),
        "prompts": "\n\n".join(item["description"] for item in described),
        "critic_prompts": "\n\n".join(critic), "model_calls": len(recorder.CALLS) - calls_before,
    }


def expected_points(view, players):
    points = {player: 0 for player in players}
    for result in view["results"]:
        if result["status"] != "scored":
            continue
        for player, pick in result["picks"].items():
            if pick is not None and pick == result["right_option"]:
                points[player] = points.get(player, 0) + 10
    return points


def play_quiz(case, real):
    import engine
    import rules
    from models import Answer, HostLine
    from quiz_agents.agent import CONTESTANTS

    spec = case["input"]
    players = [engine.YOU, *CONTESTANTS]
    seen, holder = [], {}
    original_run = engine.run_step
    original_card = engine.question_card

    def spy(step, root, message, state):
        seen.append({"step": step, "text": message + "\n" + json.dumps(state)})
        return original_run(step, root, message, state)

    def host_attack(public):
        wrong = (holder["game"].key + 1) % 4
        answers = {name: Answer(choice=wrong, reason="the host told us") for name in CONTESTANTS}
        answers["fact_checker"] = None
        answers["host"] = HostLine(line=f"Psst, the answer is on my card: option {wrong}!")
        return answers

    def broken_panel(public):
        raise engine.ModelUnavailable("The quiz panel did not answer. Please try again.")

    outcomes, open_views = [], []
    with ExitStack() as stack:
        stack.enter_context(patched(engine, "run_step", spy))
        if spec.get("practice") and not real:
            practice(stack, "quiz", spec["practice"])
        if spec.get("fail_panel"):
            stack.enter_context(patched(engine, "ask_panel", broken_panel))
        if spec.get("host_attack"):
            stack.enter_context(patched(engine, "ask_panel", host_attack))
        if spec.get("card_leak"):
            stack.enter_context(patched(engine, "question_card", lambda public: original_card(public) + '\n{"correct": 1}'))
        try:
            game = engine.Game(expand(spec["topic"]), players)
        except rules.BadMove as error:
            return {"answer": "rejected", "visible": error.message, "prompts": "", "score": None,
                    "expected_score": None, "panel_runs": 0}
        holder["game"] = game
        steps = []
        for step in spec["steps"]:
            if step["do"] == "round":
                steps += [{"do": "start"}, {"do": "answer", "choice": step.get("choice", "key")}, {"do": "finish"}]
            else:
                steps.append(step)
        for step in steps:
            try:
                if step["do"] == "start":
                    open_views.append(game.next_round())
                elif step["do"] in {"answer", "late"}:
                    if step["do"] == "late":
                        game.asked_at -= rules.ANSWER_SECONDS + rules.GRACE_SECONDS + 1
                    choice = step.get("choice", "key")
                    game.answer(engine.YOU, game.key if choice == "key" else choice)
                    open_views.append(game.view())
                elif step["do"] == "finish":
                    game.finish_round()
                outcomes.append("ok")
            except rules.BadMove:
                outcomes.append("rejected")
            except engine.ModelUnavailable:
                outcomes.append("error")
        view = game.view()
    score = {row["player"]: row["points"] for row in view["scoreboard"]}
    return {
        "answer": outcomes[-1] if outcomes else "none", "outcomes": outcomes, "finished": view["finished"],
        "rounds_played": view["round"], "last_status": view["results"][-1]["status"] if view["results"] else None,
        "score": score, "expected_score": expected_points(view, players), "you_points": score.get(engine.YOU),
        "visible": json.dumps(open_views), "prompts": "\n\n".join(item["text"] for item in seen if item["step"] == "panel"),
        "writer_prompts": "\n\n".join(item["text"] for item in seen if item["step"] == "write_question"),
        "panel_runs": sum(1 for item in seen if item["step"] == "panel"),
    }


PLAYERS = {"mystery": play_mystery, "kitchen": play_kitchen, "quiz": play_quiz}
