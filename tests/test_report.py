import csv
import json
import time
import uuid

import httpx
import pytest

import report


def row(game, run, step, start, seconds, tokens_in=100, tokens_out=50, outcome="ok", retries=0):
    call = {"started": start, "ended": start + seconds, "step": step, "input_tokens": tokens_in,
            "output_tokens": tokens_out, "outcome": outcome, "retries": retries, "model": "test-model"}
    return report.rows_for(game, run, [call])[0]


def test_percentile_on_lists_checked_by_hand():
    assert report.percentile([15, 20, 35, 40, 50], 0.5) == 35
    assert report.percentile([15, 20, 35, 40, 50], 0.95) == 50
    assert report.percentile(list(range(1, 11)), 0.5) == 5
    assert report.percentile(list(range(1, 11)), 0.95) == 10
    assert report.percentile(list(range(1, 101)), 0.95) == 95
    assert report.percentile([7], 0.5) == 7
    assert report.percentile([], 0.5) == 0.0


def test_cost_is_tokens_times_price_per_million(monkeypatch):
    monkeypatch.setattr(report, "PRICE_INPUT_PER_M", 0.10)
    monkeypatch.setattr(report, "PRICE_OUTPUT_PER_M", 0.50)
    assert report.cost({"input_tokens": 1_000_000, "output_tokens": 0}) == pytest.approx(0.10)
    assert report.cost({"input_tokens": 2000, "output_tokens": 1000}) == pytest.approx(0.0007)


def test_rows_have_the_required_columns():
    made = row("quiz", 3, "panel", 1000.0, 1.25)
    assert list(made) == report.COLUMNS
    assert made["latency_s"] == 1.25 and made["run"] == 3
    assert made["started_at"].startswith("1970-01-01T00:16:40")


def test_summary_numbers_checked_by_hand(monkeypatch):
    monkeypatch.setattr(report, "PRICE_INPUT_PER_M", 1.0)
    monkeypatch.setattr(report, "PRICE_OUTPUT_PER_M", 2.0)
    rows = [row("mystery", 1, "interrogate", 0.0, 1.0, 1000, 500),
            row("mystery", 1, "search_room", 2.0, 2.0, 1000, 500, outcome="error"),
            row("mystery", 2, "interrogate", 10.0, 3.0, 2000, 1000, retries=1)]
    figures = report.summarise("mystery", rows)
    assert figures["runs"] == 2
    assert figures["calls_avg"] == 1.5 and figures["calls_max"] == 2
    assert figures["latency_call_avg"] == 2.0
    assert figures["latency_call_p50"] == 2.0 and figures["latency_call_p95"] == 3.0
    assert figures["latency_game_avg"] == 3.5 and figures["latency_game_p95"] == 4.0
    assert figures["tokens_in_avg"] == 2000.0 and figures["tokens_out_avg"] == 1000.0
    assert figures["cost_game_avg"] == pytest.approx(0.004)
    assert figures["cost_game_max"] == pytest.approx(0.004)
    assert figures["error_rate"] == pytest.approx(1 / 3, abs=1e-4)
    assert figures["retry_rate"] == pytest.approx(1 / 3, abs=1e-4)


class FakeServices:
    def __init__(self, calls_path, tokens=100):
        self.calls_path = calls_path
        self.tokens = tokens
        self.orders = {}

    def write(self, game, step):
        now = time.time()
        call = {"game": game, "step": step, "started": now, "ended": now + 0.001, "seconds": 0.001,
                "input_tokens": self.tokens, "output_tokens": self.tokens, "model": "test-model",
                "outcome": "ok", "retries": 0}
        with self.calls_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(call) + "\n")

    def __call__(self, request):
        port, path = request.url.port, request.url.path
        if path == "/health":
            return httpx.Response(200, json={"status": "ok"})
        game_id = uuid.uuid4().hex
        if port == 8301:
            if path.endswith("/ask"):
                self.write("mystery", "interrogate")
                return httpx.Response(200, text=json.dumps({"type": "done", "game": {}}) + "\n")
            if path.endswith("/search") or path.endswith("/files"):
                self.write("mystery", path.rsplit("/", 1)[-1])
            return httpx.Response(200, json={"id": game_id})
        if port == 8302:
            if request.method == "POST":
                for step in ("inspect_pantry", "cook", "judge"):
                    self.write("kitchen", step)
                return httpx.Response(202, json={"id": game_id, "finished": False, "status": "running"})
            return httpx.Response(200, json={"id": game_id, "finished": True, "status": "served"})
        if path == "/games" or path.endswith("/next"):
            self.write("quiz", "write_question")
        if path.endswith("/answer"):
            self.write("quiz", "panel")
        return httpx.Response(200, json={"id": game_id})


@pytest.fixture
def stand_ins(tmp_path, monkeypatch):
    calls_path = tmp_path / "calls.jsonl"
    services = FakeServices(calls_path)
    monkeypatch.setenv("RECORD_FILE", str(calls_path))
    monkeypatch.setenv("INTERNAL_SECRET", "test-internal-secret-for-the-report-tests")
    monkeypatch.setattr(report, "REPORTS", tmp_path)
    monkeypatch.setattr(report, "TRANSPORT", httpx.MockTransport(services))
    monkeypatch.setattr(report, "SETTLE_SECONDS", 0)
    monkeypatch.setattr(report, "POLL_SECONDS", 0)
    monkeypatch.setattr(report, "PRICE_INPUT_PER_M", 1.0)
    monkeypatch.setattr(report, "PRICE_OUTPUT_PER_M", 1.0)
    return services


def read_csv(folder):
    path = next(folder.glob("cost_report_*.csv"))
    with path.open(encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def test_expected_calls_are_shown_before_starting():
    assert report.expected_calls(20) == {"mystery": 105, "kitchen": 63, "quiz": 210}


def test_nothing_is_played_without_a_yes(stand_ins, monkeypatch, tmp_path):
    monkeypatch.setattr("builtins.input", lambda prompt: "n")
    assert report.main(["--runs", "2"]) == 0
    assert not list(tmp_path.glob("cost_report_*"))


def test_full_report_from_recorded_calls(stand_ins, tmp_path):
    assert report.main(["--runs", "2", "--yes"]) == 0
    rows = read_csv(tmp_path)
    assert list(rows[0]) == report.COLUMNS
    for game, per_run in report.EXPECTED_CALLS.items():
        mine = [r for r in rows if r["game"] == game]
        assert sorted({int(r["run"]) for r in mine}) == [1, 2]
        assert len(mine) == per_run * 2
    summary = json.loads((tmp_path / "summary.json").read_text())
    assert {"price_input_per_m", "price_output_per_m", "model", "date"} <= set(summary)
    for game in report.SCENARIOS:
        assert summary[game]["runs"] == 2
        assert summary[game]["calls_avg"] == report.EXPECTED_CALLS[game]
        assert set(summary[game]) >= {"runs", "calls_avg", "latency_call_avg", "latency_call_p50",
                                      "latency_call_p95", "latency_game_avg", "latency_game_p95",
                                      "tokens_in_avg", "tokens_out_avg", "cost_game_avg", "cost_game_max",
                                      "error_rate"}
    text = next(tmp_path.glob("cost_report_*.md")).read_text()
    assert "Estimated cost per 1,000 games" in text and "Estimated cost per 100 games" in text


def test_warm_up_is_not_counted(stand_ins, tmp_path):
    report.main(["--runs", "1", "--yes"])
    rows = read_csv(tmp_path)
    recorded = [json.loads(line) for line in (tmp_path / "calls.jsonl").read_text().splitlines()]
    assert len(recorded) == 2 * len(rows)
    assert {r["run"] for r in rows} == {"1"}


def test_summary_can_be_recomputed_from_the_csv(stand_ins, tmp_path):
    report.main(["--runs", "2", "--yes"])
    rows = read_csv(tmp_path)
    summary = json.loads((tmp_path / "summary.json").read_text())
    for game in report.SCENARIOS:
        mine = [{**r, "run": int(r["run"]), "latency_s": float(r["latency_s"]), "cost_usd": float(r["cost_usd"]),
                 "input_tokens": int(r["input_tokens"]), "output_tokens": int(r["output_tokens"]),
                 "retries": int(r["retries"])} for r in rows if r["game"] == game]
        again = report.summarise(game, mine)
        for key in ("calls_avg", "latency_call_avg", "latency_call_p95", "cost_game_avg", "tokens_in_avg"):
            assert again[key] == summary[game][key]
        for r in mine:
            assert r["cost_usd"] == pytest.approx((r["input_tokens"] + r["output_tokens"]) / 1_000_000, abs=1e-8)


def test_spending_limit_stops_the_run(stand_ins, tmp_path):
    stand_ins.tokens = 100_000
    assert report.main(["--runs", "5", "--limit", "0.5", "--yes"]) == 0
    text = next(tmp_path.glob("cost_report_*.md")).read_text()
    assert "Stopped early" in text
    assert len({r["run"] for r in read_csv(tmp_path)}) < 5


def test_comparison_with_the_previous_run_is_included(stand_ins, tmp_path):
    report.main(["--runs", "1", "--yes"])
    report.main(["--runs", "1", "--yes"])
    assert "Compared with the previous run" in next(tmp_path.glob("cost_report_*.md")).read_text()


def test_refuses_to_start_when_a_service_is_down(monkeypatch, tmp_path):
    monkeypatch.setattr(report, "REPORTS", tmp_path)
    monkeypatch.setattr(report, "TRANSPORT", httpx.MockTransport(lambda request: httpx.Response(503)))
    assert report.main(["--runs", "1", "--yes"]) == 1
