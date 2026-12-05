import re
from datetime import datetime
from time import monotonic

from sqlalchemy import DateTime, ForeignKey, Index, String, case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Mapped, mapped_column

from db import Base, User, now

GAMES = ["mystery", "kitchen", "quiz"]
BOARD_SIZE = 10
CACHE_SECONDS = 30
RANKING = {
    "mystery": "Most cases solved, then fewest questions used on the solved cases.",
    "kitchen": "Highest total critic score for served dishes, then fewest redos on those dishes.",
    "quiz": "Most total points across finished games, then most games finished.",
}
COLUMNS = {
    "mystery": ("cases_solved", "questions_used"),
    "kitchen": ("total_score", "redos"),
    "quiz": ("total_points", "games_finished"),
}
GAME_ID = re.compile(r"[0-9a-f]{32}")
CACHE = {}


class Result(Base):
    __tablename__ = "results"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    game: Mapped[str] = mapped_column(String(10))
    game_ref: Mapped[str] = mapped_column(String(40), unique=True)
    outcome: Mapped[str] = mapped_column(String(10))
    points: Mapped[int]
    effort: Mapped[int]
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


Index("results_game_user", Result.game, Result.user_id)


def result_from(game, reply):
    if not isinstance(reply, dict) or not isinstance(reply.get("id"), str) or not GAME_ID.fullmatch(reply["id"]):
        return None
    ref = f"{game}:{reply['id']}"
    status = reply.get("status")
    if game == "mystery" and status in {"won", "lost"}:
        return ref, status, 1 if status == "won" else 0, int(reply.get("questions_used", 0))
    if game == "kitchen" and status in {"served", "refused"}:
        score = (reply.get("dish") or {}).get("score", 0) if status == "served" else 0
        return ref, status, int(score), int(reply.get("redos", 0))
    if game == "quiz" and reply.get("finished") is True:
        points = next((row.get("points", 0) for row in reply.get("scoreboard", []) if row.get("player") == "you"), 0)
        return ref, "finished", int(points), 1
    return None


def record_result(db, user_id, game, game_ref, outcome, points, effort):
    if game not in GAMES:
        raise ValueError(f"Unknown game {game}")
    if db.scalar(select(Result.id).where(Result.game_ref == game_ref)) is not None:
        return False
    db.add(Result(user_id=user_id, game=game, game_ref=game_ref, outcome=outcome, points=points, effort=effort))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        return False
    CACHE.pop(game, None)
    return True


def measures(game):
    if game == "mystery":
        won = Result.outcome == "won"
        return func.sum(case((won, 1), else_=0)), func.sum(case((won, Result.effort), else_=0)), False
    if game == "kitchen":
        served = Result.outcome == "served"
        return func.sum(case((served, Result.points), else_=0)), func.sum(case((served, Result.effort), else_=0)), False
    return func.sum(Result.points), func.count(Result.id), True


def ranking(db, game):
    first, second, second_high_is_better = measures(game)
    rows = db.execute(
        select(User.id, User.username, User.game_id, first.label("first"), second.label("second"))
        .join(Result, Result.user_id == User.id)
        .where(Result.game == game)
        .group_by(User.id, User.username, User.game_id)
    ).all()
    rows.sort(key=lambda row: (-(row.first or 0), -(row.second or 0) if second_high_is_better else (row.second or 0),
                               row.username.lower()))
    names = COLUMNS[game]
    return [{"rank": number, "user_id": row.id, "username": row.username, "game_id": row.game_id,
             names[0]: int(row.first or 0), names[1]: int(row.second or 0)}
            for number, row in enumerate(rows, start=1)]


def public(row):
    return {key: value for key, value in row.items() if key != "user_id"}


def board(db, game, player_id):
    cached = CACHE.get(game)
    if cached and monotonic() - cached[0] < CACHE_SECONDS:
        rows = cached[1]
    else:
        rows = ranking(db, game)
        CACHE[game] = (monotonic(), rows)
    mine = next((public(row) for row in rows if row["user_id"] == player_id), None)
    return {"game": game, "rule": RANKING[game], "top": [public(row) for row in rows[:BOARD_SIZE]], "you": mine}
