import json
import logging
from logging.handlers import TimedRotatingFileHandler

import pytest

import logs


@pytest.fixture
def captured(caplog):
    caplog.set_level(logging.INFO, logger="arcade.events")
    return caplog


def lines(caplog):
    return [json.loads(record.getMessage()) for record in caplog.records if record.name == "arcade.events"]


def test_request_ids_look_right():
    request_id = logs.new_request_id()
    assert logs.valid_request_id(request_id) == request_id
    assert logs.valid_request_id("req_1234; DROP TABLE") is None
    assert logs.valid_request_id(None) is None


@pytest.mark.parametrize("name", ["password", "password_again", "refresh_token", "x-internal-secret", "api_key",
                                  "Authorization", "cookie", "system_prompt", "email", "answer_key", "solution",
                                  "killer", "question_card"])
def test_never_logged_field_names_are_dropped(name):
    assert logs.clean_fields({name: "something private", "step": "ask"}) == {"step": "ask"}


def test_long_values_are_cut():
    cleaned = logs.clean_fields({"note": "x" * 1000})
    assert len(cleaned["note"]) <= logs.MAX_FIELD_LENGTH + len("...[cut]")
    assert cleaned["note"].endswith("...[cut]")


def test_known_secret_values_are_hidden_wherever_they_appear(monkeypatch):
    monkeypatch.setenv("LLM_API_KEY", "sk-test-1234567890abcdef")
    cleaned = logs.clean_fields({"message": "calling with sk-test-1234567890abcdef now"})
    assert "sk-test-1234567890abcdef" not in cleaned["message"]
    assert logs.HIDDEN in cleaned["message"]


def test_one_json_object_per_line_with_the_required_fields(captured):
    logs.start_request("req_0123456789ab", "GA-TEST1234")
    logs.log_event("info", "model_call", None, game="quiz", step="panel", model="gpt-x", input_tokens=10,
                   output_tokens=5, latency_ms=812, cost_usd=0.00001, outcome="ok", password="Hunter2-secret!")
    line = lines(captured)[-1]
    assert {"time", "service", "level", "event", "request_id", "player_id"} <= set(line)
    assert line["request_id"] == "req_0123456789ab" and line["player_id"] == "GA-TEST1234"
    assert line["level"] == "INFO" and line["time"].endswith("Z")
    assert line["input_tokens"] == 10 and line["outcome"] == "ok"
    assert "password" not in line and "Hunter2" not in json.dumps(line)


def test_files_rotate_daily_and_keep_a_week(tmp_path, monkeypatch):
    monkeypatch.setattr(logs, "LOG_FOLDER", tmp_path)
    monkeypatch.setattr(logs, "_logger", None)
    monkeypatch.setenv("LOG_TO_FILE", "1")
    logger = logging.getLogger("arcade.events")
    saved = list(logger.handlers)
    logger.handlers.clear()
    try:
        logs.log_event("info", "hello", None)
        rotating = [h for h in logger.handlers if isinstance(h, TimedRotatingFileHandler)]
        assert rotating and rotating[0].backupCount == logs.KEEP_DAYS and rotating[0].when == "MIDNIGHT"
        for handler in rotating:
            handler.flush()
        assert '"event": "hello"' in (tmp_path / f"{logs.SERVICE_NAME}.log").read_text(encoding="utf-8")
    finally:
        for handler in logger.handlers:
            handler.close()
        logger.handlers[:] = saved
        monkeypatch.setattr(logs, "_logger", None)


def test_timed_model_call_records_tokens_from_the_reply(monkeypatch, captured):
    import recorder

    class Reply:
        usage_metadata = {"input_tokens": 42, "output_tokens": 7}

    monkeypatch.setenv("LLM_MODEL", "test-model")
    before = len(recorder.CALLS)
    assert logs.timed_model_call("mystery", "interrogate", None, lambda: Reply()).usage_metadata
    call = recorder.CALLS[before]
    assert call["input_tokens"] == 42 and call["output_tokens"] == 7 and call["model"] == "test-model"


def test_timed_model_call_records_failures(monkeypatch):
    import recorder

    def broken():
        raise TimeoutError("slow")

    with pytest.raises(TimeoutError):
        logs.timed_model_call("mystery", "interrogate", None, broken)
    assert recorder.CALLS[-1]["outcome"] == "error"


def test_token_counts_are_kept_but_only_as_numbers():
    kept = logs.clean_fields({"input_tokens": 120, "output_tokens": 30})
    assert kept == {"input_tokens": 120, "output_tokens": 30}
    assert logs.clean_fields({"input_tokens": "sk-sneaky-value", "access_token": 5}) == {}


def test_every_model_call_writes_one_model_call_line_with_cost(monkeypatch, captured):
    import recorder

    monkeypatch.setenv("PRICE_INPUT_PER_M", "0.10")
    monkeypatch.setenv("PRICE_OUTPUT_PER_M", "0.50")
    logs.start_request("req_aaaaaaaaaaaa", "GA-COST0001")
    recorder.record("quiz", "panel", 0.0, 1_000_000, 1_000_000, "gpt-x")
    line = [item for item in lines(captured) if item["event"] == "model_call"][-1]
    assert line["request_id"] == "req_aaaaaaaaaaaa" and line["player_id"] == "GA-COST0001"
    assert line["game"] == "quiz" and line["step"] == "panel" and line["model"] == "gpt-x"
    assert line["input_tokens"] == 1_000_000 and line["cost_usd"] == 0.6 and line["outcome"] == "ok"


def test_a_background_thread_keeps_the_request_id():
    import threading

    logs.start_request("req_bbbbbbbbbbbb", "GA-THREAD01")
    seen = []
    thread = threading.Thread(target=logs.in_this_request(lambda: seen.append(logs.current_request_id())))
    thread.start()
    thread.join()
    assert seen == ["req_bbbbbbbbbbbb"]


def test_old_log_files_are_deleted(tmp_path):
    import os
    import time

    old = tmp_path / "quiz.log.2026-01-01"
    new = tmp_path / "quiz.log"
    old.write_text("old")
    new.write_text("new")
    eight_days_ago = time.time() - 8 * 86400
    os.utime(old, (eight_days_ago, eight_days_ago))
    assert logs.delete_old_logs(tmp_path) == ["quiz.log.2026-01-01"]
    assert new.exists() and not old.exists()


def test_tracing_is_off_unless_switched_on_and_only_sends_to_this_machine(monkeypatch, captured):
    import tracing

    monkeypatch.delenv("PHOENIX_COLLECTOR_ENDPOINT", raising=False)
    assert tracing.start_tracing("quiz") is False
    monkeypatch.setenv("PHOENIX_COLLECTOR_ENDPOINT", "https://traces.example.com/v1/traces")
    assert tracing.start_tracing("quiz") is False
    assert lines(captured)[-1]["event"] == "tracing_refused"
    assert tracing.is_local("http://127.0.0.1:6006/v1/traces")


def test_the_harness_logs_failed_safety_checks_without_the_text(captured):
    pytest.importorskip("pydantic")
    import guard

    with pytest.raises(guard.Rejected):
        guard.clean_input("x")
    with pytest.raises(guard.Leak):
        guard.never_in("the answer is Mars", ["mars"])
    events = {item["event"]: item for item in lines(captured)}
    assert "rejected_input" in events and "safety_check_failed" in events
    assert "Mars" not in json.dumps(list(events.values()))


def test_logcheck_finds_a_planted_secret_and_passes_a_clean_log(tmp_path, monkeypatch, capsys):
    import logcheck

    monkeypatch.setattr(logcheck, "LOG_FOLDER", tmp_path)
    monkeypatch.setattr(logcheck, "env_secrets", lambda: {"LLM_API_KEY": "sk-planted-secret-123456"})
    assert logcheck.main(["secrets"]) == 2, "an empty log folder must never count as a pass"
    clean = {"time": "2026-12-04T00:00:00.000Z", "service": "quiz", "level": "INFO", "event": "request",
             "request_id": "req_aaaaaaaaaaaa", "player_id": "GA-1"}
    (tmp_path / "quiz.log").write_text(json.dumps(clean) + "\n", encoding="utf-8")
    assert logcheck.main(["secrets", "--also", "Blue-Kettle-Sunrise-42"]) == 0
    assert logcheck.main(["follow", "req_aaaaaaaaaaaa"]) == 0
    (tmp_path / "gateway.log").write_text(json.dumps({**clean, "note": "sk-planted-secret-123456"}) + "\n"
                                          + json.dumps({**clean, "password": "x"}) + "\n", encoding="utf-8")
    assert logcheck.main(["secrets"]) == 1
    printed = capsys.readouterr().out
    assert "FOUND LLM_API_KEY in gateway.log line 1" in printed and "forbidden field 'password'" in printed
    assert "sk-planted-secret-123456" not in printed, "the checker must never print the secret it found"
