import threading
import time
import uuid

import flow as cooking
import logs
import rules

RUNNING = "running"
FAILED = "failed"
FAILED_MESSAGE = "The kitchen had a problem and nothing was served. Please try again."
JOBS = {}
ACTIVE = {}
LOCK = threading.Lock()


class Busy(Exception):
    pass


class NotFound(Exception):
    pass


def clean_servings(servings):
    if not isinstance(servings, int) or not 1 <= servings <= rules.MAX_SERVINGS:
        raise rules.BadOrder(f"Servings must be a whole number from 1 to {rules.MAX_SERVINGS}.")
    return servings


def start_job(player, ingredients, allergies, servings=2):
    order = {
        "ingredients": rules.clean_ingredients(ingredients),
        "allergies": rules.clean_allergies(allergies),
        "servings": clean_servings(servings),
    }
    with LOCK:
        if player in ACTIVE:
            raise Busy("Your dish is still cooking. Wait for it to finish first.")
        job_id = uuid.uuid4().hex
        job = {"id": job_id, "player": player, "status": RUNNING, "order": order, "flow": cooking.CookingFlow(),
               "started": time.time(), "finished": None, "message": ""}
        JOBS[job_id] = job
        ACTIVE[player] = job_id
    job["thread"] = threading.Thread(target=logs.in_this_request(run_job), args=(job,), daemon=True)
    job["thread"].start()
    return view(job)


def run_job(job):
    try:
        job["flow"].kickoff(inputs=job["order"])
        job["status"] = job["flow"].state.outcome or "refused"
        logs.log_event("info", "job_finished", game="kitchen", outcome=job["status"],
                       attempts=job["flow"].state.attempt)
    except Exception as error:
        logs.log_event("error", "job_failed", game="kitchen", error_type=type(error).__name__)
        job["status"] = FAILED
        job["message"] = FAILED_MESSAGE
        job["flow"].state.served = None
    finally:
        job["finished"] = time.time()
        with LOCK:
            if ACTIVE.get(job["player"]) == job["id"]:
                del ACTIVE[job["player"]]


def get_job(job_id, player):
    job = JOBS.get(job_id)
    if job is None or job["player"] != player:
        raise NotFound("No such order.")
    return view(job)


def wait(job_id, timeout=60):
    JOBS[job_id]["thread"].join(timeout)
    return view(JOBS[job_id])


def view(job):
    state = job["flow"].state
    served = state.served if job["status"] == "served" else None
    attempts = state.attempt
    return {
        "id": job["id"],
        "status": job["status"],
        "finished": job["status"] != RUNNING,
        "progress": list(state.progress),
        "attempts": attempts,
        "redos": max(0, attempts - 1),
        "rounds": list(state.rounds),
        "usable": list(state.usable),
        "rejected": list(state.rejected),
        "set_aside": list(state.set_aside),
        "dish": served,
        "reason": job["message"] or (state.reason if job["status"] == "refused" else ""),
    }
