import random
import re

ROUNDS = 5
ANSWER_SECONDS = 30
GRACE_SECONDS = 2
POINTS = 10
QUESTION_TRIES = 3
TOPIC_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9 &'\-]{1,39}")
OPTIONS = 4

mixer = random.SystemRandom()


class BadMove(ValueError):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.message = message
        self.status = status


def clean_topic(topic):
    topic = re.sub(r"\s+", " ", topic if isinstance(topic, str) else "").strip()
    if not TOPIC_PATTERN.fullmatch(topic):
        raise BadMove("Choose a topic of 2 to 40 letters, numbers, spaces, & ' or -, such as 'Space' or 'World history'.")
    return topic


def shuffled(question):
    order = list(range(OPTIONS))
    mixer.shuffle(order)
    options = [question.options[index] for index in order]
    return type(question)(question=question.question, options=options, correct=order.index(question.correct))


def in_time(asked_at, now):
    return 0 <= now - asked_at <= ANSWER_SECONDS + GRACE_SECONDS


def score(scores, correct, choices):
    board = dict(scores)
    for player, choice in choices.items():
        board.setdefault(player, 0)
        if choice is not None and choice == correct:
            board[player] += POINTS
    return board
