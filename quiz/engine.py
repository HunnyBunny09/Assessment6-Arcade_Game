import asyncio
import json
import re
import time
import uuid

from google.adk.runners import InMemoryRunner
from google.genai import types
from pydantic import BaseModel

import guard
import logs
import rules
from llm import GAME, model_name
from models import Answer, HostLine, Question
from quiz_agents import agent as crew
from recorder import record

APP = "quiz"
YOU = "you"
RUNNER_USER = "quiz-engine"


KEY_MARKERS = ['"correct"', "right_option", "answer key", "correct answer", "correct option"]


class ModelUnavailable(RuntimeError):
    pass


class LeakBlocked(ModelUnavailable):
    pass


def as_shape(value, shape):
    if value is None:
        return None
    if isinstance(value, shape):
        return value
    if isinstance(value, BaseModel):
        value = value.model_dump()
    if isinstance(value, types.Content):
        value = "".join(part.text or "" for part in value.parts or [])
    if isinstance(value, str):
        found = re.search(r"\{.*\}", value, re.DOTALL)
        if not found:
            return None
        try:
            value = json.loads(found.group(0))
        except json.JSONDecodeError:
            return None
    if not isinstance(value, dict):
        return None
    return guard.validate(value, shape, GAME)


async def run_agent(root, message, state):
    runner = InMemoryRunner(agent=root, app_name=APP)
    session = await runner.session_service.create_session(app_name=APP, user_id=RUNNER_USER, state=state)
    outputs, texts, tokens = {}, {}, [0, 0]
    content = types.Content(role="user", parts=[types.Part(text=message)])
    async for event in runner.run_async(user_id=RUNNER_USER, session_id=session.id, new_message=content):
        output = getattr(event, "output", None)
        if isinstance(output, dict):
            outputs.update(output)
        elif output is not None and event.author:
            outputs[event.author] = output
        if event.content and event.content.parts and event.author:
            text = "".join(part.text or "" for part in event.content.parts)
            if text.strip():
                texts[event.author] = text
        usage = getattr(event, "usage_metadata", None)
        if usage:
            tokens[0] += usage.prompt_token_count or 0
            tokens[1] += usage.candidates_token_count or 0
    finished = await runner.session_service.get_session(app_name=APP, user_id=RUNNER_USER, session_id=session.id)
    return outputs, texts, dict(finished.state), tokens


def pick(name, shape, outputs, texts, state):
    for value in (state.get(name), outputs.get(name), texts.get(name)):
        found = as_shape(value, shape)
        if found is not None:
            return found
    return None


def run_step(step, root, message, state):
    started = time.time()
    try:
        outputs, texts, final_state, tokens = asyncio.run(run_agent(root, message, state))
    except Exception as error:
        record(GAME, step, started, 0, 0, model_name(), outcome="error")
        raise ModelUnavailable("The quiz panel did not answer. Please try again.") from error
    record(GAME, step, started, tokens[0], tokens[1], model_name())
    return outputs, texts, final_state


def write_question(topic):
    for attempt in range(rules.QUESTION_TRIES):
        try:
            outputs, texts, state = run_step("write_question", crew.question_writer(), f"Subject: {topic}",
                                             {"topic": topic})
        except ModelUnavailable:
            logs.log_event("warning", "question_retry", game="quiz", attempt=attempt + 1, reason="model_error")
            continue
        question = pick("question_writer", Question, outputs, texts, state)
        if question is not None and len(set(question.options)) == rules.OPTIONS:
            return question
    raise ModelUnavailable("The question writer could not produce a usable question. Please try again.")


def question_card(public):
    lines = [public["question"]] + [f"Option {number}: {text}" for number, text in enumerate(public["options"])]
    return "\n".join(lines)


def ask_panel(public):
    card = question_card(public)
    try:
        guard.never_in(card, KEY_MARKERS)
    except guard.Leak as leak:
        logs.log_event("error", "key_leak_blocked", game="quiz")
        raise LeakBlocked("The question card looked like it carried the answer, so this round was skipped.") from leak
    outputs, texts, state = run_step("panel", crew.root_agent, card, {"question_card": card})
    answers = {name: pick(name, Answer, outputs, texts, state) for name in ["fact_checker", *crew.CONTESTANTS]}
    answers["host"] = pick("host", HostLine, outputs, texts, state)
    return answers


class Game:
    def __init__(self, topic, players):
        self.id = uuid.uuid4().hex
        self.topic = rules.clean_topic(topic)
        self.players = list(dict.fromkeys(players))
        self.scores = {player: 0 for player in self.players}
        self.round = 0
        self.public = None
        self.key = None
        self.asked_at = None
        self.answers = {}
        self.open = False
        self.finished = False
        self.results = []

    def next_round(self):
        if self.finished or self.round >= rules.ROUNDS:
            raise rules.BadMove("This game is over.", 409)
        if self.open:
            raise rules.BadMove("Finish this round first.", 409)
        question = rules.shuffled(write_question(self.topic))
        self.key = question.correct
        self.public = {"question": question.question, "options": list(question.options)}
        self.round += 1
        self.answers = {}
        self.asked_at = time.time()
        self.open = True
        return self.view()

    def answer(self, player, choice):
        if not self.open:
            raise rules.BadMove("There is no open question right now.", 409)
        if player not in self.players:
            raise rules.BadMove("You are not playing in this game.", 403)
        if player in self.answers:
            raise rules.BadMove("You have already answered this question.", 409)
        if not isinstance(choice, int) or isinstance(choice, bool) or not 0 <= choice < rules.OPTIONS:
            raise rules.BadMove("Pick option 0, 1, 2 or 3.")
        if not rules.in_time(self.asked_at, time.time()):
            raise rules.BadMove("Time is up. That answer was too late to count.", 409)
        self.answers[player] = choice
        return self.view()

    def finish_round(self):
        if not self.open:
            raise rules.BadMove("There is no open question right now.", 409)
        result = {"round": self.round, "question": self.public["question"], "options": self.public["options"],
                  "right_option": self.key, "picks": {}, "reasons": {}, "host": "", "status": "scored"}
        try:
            panel = ask_panel(self.public)
        except ModelUnavailable:
            result["status"] = "skipped"
        else:
            choices = {player: self.answers.get(player) for player in self.players if player == YOU}
            for name in crew.CONTESTANTS:
                if name in self.players:
                    reply = panel.get(name)
                    choices[name] = reply.choice if reply else None
                    result["reasons"][name] = reply.reason[:200] if reply else "No answer."
            checker = panel.get("fact_checker")
            result["host"] = panel["host"].line[:300] if panel.get("host") else ""
            result["picks"] = choices
            if checker is not None and checker.choice != self.key:
                result["status"] = "disputed"
            else:
                self.scores = rules.score(self.scores, self.key, choices)
        self.results.append(result)
        self.open = False
        self.key = None
        self.public = None
        level = "info" if result["status"] == "scored" else "warning"
        logs.log_event(level, "round_" + result["status"], game="quiz", game_id=self.id, round=self.round)
        if self.round >= rules.ROUNDS:
            self.finished = True
        return self.view()

    def view(self):
        seconds_left = None
        if self.open:
            seconds_left = max(0, int(rules.ANSWER_SECONDS - (time.time() - self.asked_at)))
        board = sorted(self.scores.items(), key=lambda item: (-item[1], item[0]))
        return {
            "id": self.id,
            "topic": self.topic,
            "round": self.round,
            "rounds": rules.ROUNDS,
            "open": self.open,
            "finished": self.finished,
            "question": dict(self.public) if self.open else None,
            "seconds_left": seconds_left,
            "answered": YOU in self.answers if self.open else None,
            "scoreboard": [{"player": player, "points": points} for player, points in board],
            "results": [dict(item) for item in self.results],
        }
