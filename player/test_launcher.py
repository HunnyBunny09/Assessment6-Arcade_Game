"""Checks the launcher's logic without opening any window. Run:  python -m pytest player/test_launcher.py"""
import http.server
import json
import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import launcher  # noqa: E402


def test_settings_round_trip_and_secrets_are_made_once(tmp_path):
    settings = launcher.ensure_secrets({"LLM_API_KEY": "k", "LLM_MODEL": "m"})
    launcher.save_settings(settings, tmp_path)
    again = launcher.ensure_secrets(launcher.load_settings(tmp_path))
    assert again["JWT_SECRET"] == settings["JWT_SECRET"] != again["INTERNAL_SECRET"]
    assert len(again["JWT_SECRET"]) >= 40


def test_missing_or_broken_settings_file_means_first_run(tmp_path):
    assert launcher.load_settings(tmp_path) == {}
    launcher.settings_path(tmp_path).write_text("not json", encoding="utf-8")
    assert launcher.load_settings(tmp_path) == {}
    assert not launcher.is_ready({})
    assert not launcher.is_ready({"LLM_API_KEY": "k"})
    assert launcher.is_ready({"LLM_API_KEY": "k", "LLM_MODEL": "m"})


def test_player_environment_uses_a_file_database_and_memory_counters(tmp_path):
    env = launcher.build_env(launcher.ensure_secrets({"LLM_API_KEY": "k", "LLM_MODEL": "m"}), tmp_path)
    assert env["DATABASE_URL"].startswith("sqlite:///")
    assert env["REDIS_URL"] == "memory://"
    assert env["LOG_TO_FILE"] == "0"
    assert env["NUXT_PUBLIC_PASSWORD_RESET"] == "off"
    assert env["NUXT_PUBLIC_ERROR_DIALOG"] == "on"
    assert "MAIL_USER" not in env
    assert env["JWT_SECRET"] and env["INTERNAL_SECRET"] and env["JWT_SECRET"] != env["INTERNAL_SECRET"]


def test_password_reset_turns_on_only_when_an_email_is_given(tmp_path):
    base = launcher.ensure_secrets({"LLM_API_KEY": "k", "LLM_MODEL": "m", "MAIL_USER": "a@b.c"})
    assert launcher.build_env(base, tmp_path)["NUXT_PUBLIC_PASSWORD_RESET"] == "off"  # an address alone is not enough
    base["MAIL_PASSWORD"] = "app-password"
    env = launcher.build_env(base, tmp_path)
    assert env["NUXT_PUBLIC_PASSWORD_RESET"] == "on" and env["MAIL_HOST"] == "smtp.gmail.com"


def test_services_start_games_first_then_gateway_then_web():
    names = [name for name, _ in launcher.service_commands(Path("."), dev=False)]
    assert names == ["mystery", "kitchen", "quiz", "gateway", "web"]


def test_every_service_listens_on_its_own_port():
    ports = dict(launcher.SERVICES)
    assert ports == {"mystery": 8301, "kitchen": 8302, "quiz": 8303, "gateway": 8300}


class _Fake(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        good = self.headers.get("Authorization") == "Bearer good-key" and self.path == "/models"
        self.send_response(200 if good else 401)
        self.end_headers()
        self.wfile.write(json.dumps({"data": []}).encode())

    def log_message(self, *args):
        pass


def _serve():
    server = http.server.HTTPServer(("127.0.0.1", 0), _Fake)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}"


def test_key_test_accepts_a_good_key_and_explains_a_bad_one():
    server, base = _serve()
    try:
        assert launcher.test_key("good-key", base)[0] is True
        ok, message = launcher.test_key("wrong", base)
        assert ok is False and "refused" in message
        assert launcher.test_key("", base)[0] is False
    finally:
        server.shutdown()


def test_key_test_refuses_plain_http_to_other_hosts():
    ok, message = launcher.test_key("k", "http://example.com/v1")
    assert ok is False and "https" in message


def test_key_test_says_so_when_the_provider_cannot_be_reached():
    ok, message = launcher.test_key("k", "http://127.0.0.1:9", timeout=2)
    assert ok is False and "reach" in message


def test_ports_in_use_reports_a_busy_port():
    import socket

    holder = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    holder.bind(("127.0.0.1", launcher.WEB_PORT))
    holder.listen(1)
    try:
        assert launcher.WEB_PORT in launcher.ports_in_use()
    finally:
        holder.close()
    assert launcher.WEB_PORT not in launcher.ports_in_use()


def test_pid_file_round_trip_and_bad_files_are_ignored(tmp_path):
    launcher.write_pids([[123, "gateway"], [456, "node"]], tmp_path)
    assert launcher.read_pids(tmp_path) == [[123, "gateway"], [456, "node"]]
    launcher.pids_path(tmp_path).write_text("garbage", encoding="utf-8")
    assert launcher.read_pids(tmp_path) == []
    assert launcher.read_pids(tmp_path / "missing") == []


def test_leftovers_are_stopped_only_when_the_program_name_matches(tmp_path):
    launcher.write_pids([[1, "gateway"], [2, "mystery"], [3, "quiz"]], tmp_path)
    names = {1: "gateway.exe", 2: "chrome.exe", 3: None}  # 2 is a reused id now belonging to another program, 3 is gone
    killed = []
    stopped = launcher.stop_leftovers(tmp_path, find=names.get, kill=killed.append)
    assert stopped == killed == [1]
    assert not launcher.pids_path(tmp_path).exists()
