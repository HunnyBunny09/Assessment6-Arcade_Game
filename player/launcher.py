"""PlayHaven Arcade launcher (Player build).

Starts the gateway, the three games and the web app on 127.0.0.1, opens the browser, and stops everything when the
launcher window is closed. On first run it asks for the model key. Only the Python standard library is used, so it can be
packed into the installer on its own.

Player data (database, saved games, logs and the settings file with the key) lives in the player's own data folder,
never in the installer or the repository.
"""
import json
import os
import secrets
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

APP_NAME = "PlayHavenArcade"
WEB_PORT = 3100
SERVICES = [("mystery", 8301), ("kitchen", 8302), ("quiz", 8303), ("gateway", 8300)]  # games first, gateway last
DEFAULT_BASE_URL = "https://api.openai.com/v1"


# --- where things live -------------------------------------------------------------------------------------------
def data_dir():
    """The player's own folder: %APPDATA%\\PlayHavenArcade on Windows, ~/.local/share/playhaven-arcade on Linux."""
    override = os.environ.get("ARCADE_DATA_DIR", "").strip()
    if override:
        return Path(override)
    if sys.platform.startswith("win"):
        return Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / APP_NAME
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / "playhaven-arcade"


def settings_path(folder=None):
    return Path(folder or data_dir()) / "settings.json"


def app_dir():
    """The installed program's folder (next to the launcher program)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


# --- settings ----------------------------------------------------------------------------------------------------
def load_settings(folder=None):
    path = settings_path(folder)
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        saved = {}
    return saved if isinstance(saved, dict) else {}


def save_settings(settings, folder=None):
    path = settings_path(folder)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(settings, indent=2), encoding="utf-8")
    try:
        path.chmod(0o600)  # only this player may read the key (no effect on Windows)
    except OSError:
        pass


def ensure_secrets(settings):
    """Make the two private values once, then keep them, so sign-ins survive a restart."""
    for name in ("JWT_SECRET", "INTERNAL_SECRET"):
        if not settings.get(name):
            settings[name] = secrets.token_urlsafe(48)
    return settings


def is_ready(settings):
    return bool(str(settings.get("LLM_API_KEY", "")).strip() and str(settings.get("LLM_MODEL", "")).strip())


def email_enabled(settings):
    return bool(str(settings.get("MAIL_USER", "")).strip() and str(settings.get("MAIL_PASSWORD", "")).strip())


# --- the model key test ------------------------------------------------------------------------------------------
def test_key(api_key, base_url=DEFAULT_BASE_URL, timeout=15):
    """Ask the model provider to list models with this key. Returns (ok, plain-language message)."""
    key = (api_key or "").strip()
    if not key:
        return False, "Type your model key first."
    url = (base_url or DEFAULT_BASE_URL).rstrip("/") + "/models"
    if not url.startswith(("https://", "http://127.0.0.1", "http://localhost")):
        return False, "The address must start with https://"
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as reply:
            return (True, "The key works.") if reply.status == 200 else (False, f"The provider answered {reply.status}.")
    except urllib.error.HTTPError as error:
        if error.code in (401, 403):
            return False, "The provider refused this key. Check that it is copied completely."
        return False, f"The provider answered {error.code}."
    except (urllib.error.URLError, OSError):
        return False, "Could not reach the provider. Check your internet connection and the address."


# --- the settings the services read ------------------------------------------------------------------------------
def build_env(settings, folder=None):
    folder = Path(folder or data_dir())
    env = {
        "LLM_PROVIDER": str(settings.get("LLM_PROVIDER") or "openai"),
        "LLM_MODEL": str(settings.get("LLM_MODEL", "")),
        "LLM_API_KEY": str(settings.get("LLM_API_KEY", "")),
        "LLM_BASE_URL": str(settings.get("LLM_BASE_URL", "")),
        "PRICE_INPUT_PER_M": "0",
        "PRICE_OUTPUT_PER_M": "0",
        "JWT_SECRET": str(settings.get("JWT_SECRET", "")),
        "INTERNAL_SECRET": str(settings.get("INTERNAL_SECRET", "")),
        # Player build: a database file and in-memory counters (one process, one player).
        "DATABASE_URL": "sqlite:///" + (folder / "arcade.sqlite").as_posix(),
        "REDIS_URL": "memory://",
        "MYSTERY_SAVES": str(folder / "mystery.sqlite"),
        "LOG_TO_FILE": "0",  # the launcher writes each service's output to its own log file
        "NUXT_GATEWAY_URL": "http://127.0.0.1:8300",
        "NUXT_PUBLIC_PASSWORD_RESET": "on" if email_enabled(settings) else "off",
        "NUXT_PUBLIC_ERROR_DIALOG": "on",  # Player build: show errors in a dialog box
        "HOST": "127.0.0.1",
        "PORT": str(WEB_PORT),
    }
    if email_enabled(settings):
        env.update({
            "MAIL_HOST": str(settings.get("MAIL_HOST") or "smtp.gmail.com"),
            "MAIL_PORT": str(settings.get("MAIL_PORT") or "587"),
            "MAIL_USER": str(settings["MAIL_USER"]),
            "MAIL_PASSWORD": str(settings["MAIL_PASSWORD"]),
            "MAIL_FROM": str(settings["MAIL_USER"]),
        })
    return env


def service_commands(root=None, dev=False):
    """(name, command) for every process. Installed layout: services\\<name>\\<name>.exe and node\\node.exe."""
    root = Path(root or app_dir())
    exe = ".exe" if sys.platform.startswith("win") else ""
    commands = []
    for name, port in SERVICES:
        if dev:
            python = root / name / (".venv/Scripts/python.exe" if exe else ".venv/bin/python")
            commands.append((name, [str(python), str(root / "player" / "run_service.py"), name, str(port)]))
        else:
            commands.append((name, [str(root / "services" / name / f"{name}{exe}"), str(port)]))
    node = "node" if dev else str(root / "node" / f"node{exe}")
    commands.append(("web", [node, str(root / "web" / ".output" / "server" / "index.mjs") if dev
                             else str(root / "web" / "server" / "index.mjs")]))
    return commands


def pids_path(folder=None):
    return Path(folder or data_dir()) / "running.json"


def write_pids(entries, folder=None):
    """Remember which programs this launcher started, so the next start can clean up if this one was killed."""
    path = pids_path(folder)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(entries), encoding="utf-8")


def read_pids(folder=None):
    try:
        entries = json.loads(pids_path(folder).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    good = [e for e in entries if isinstance(e, list) and len(e) == 2 and isinstance(e[0], int) and isinstance(e[1], str)]
    return good if isinstance(entries, list) else []


def _running_program(pid):
    """The program name of a running process id, or None if it is gone."""
    try:
        if sys.platform.startswith("win"):
            out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"], capture_output=True,
                                 text=True, creationflags=subprocess.CREATE_NO_WINDOW).stdout.strip()
            return out.split('","')[0].strip('"') if out and not out.startswith("INFO") else None
        return Path(f"/proc/{pid}/comm").read_text().strip()
    except (OSError, ValueError):
        return None


def _kill(pid):
    if sys.platform.startswith("win"):
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    else:
        os.kill(pid, 15)


def stop_leftovers(folder=None, find=_running_program, kill=_kill):
    """Stop programs a previous launcher started and did not stop. A process is only stopped when its program name
    still matches what we started, so a reused process id never hurts an unrelated program."""
    stopped = []
    for pid, name in read_pids(folder):
        found = find(pid)
        if found and found.lower().removesuffix(".exe")[:15] == name.lower().removesuffix(".exe")[:15]:
            try:
                kill(pid)
                stopped.append(pid)
            except OSError:
                pass
    try:
        pids_path(folder).unlink()
    except OSError:
        pass
    return stopped


def ports_in_use():
    """Which of the arcade's ports another program already holds (for example a Docker copy of the arcade)."""
    import socket

    busy = []
    for port in [WEB_PORT] + [number for _, number in SERVICES]:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.settimeout(0.5)
            if probe.connect_ex(("127.0.0.1", port)) == 0:
                busy.append(port)
    return busy


# --- running everything ------------------------------------------------------------------------------------------
class Arcade:
    def __init__(self, settings, folder=None, root=None, dev=False):
        self.settings = settings
        self.folder = Path(folder or data_dir())
        self.root = Path(root or app_dir())
        self.dev = dev
        self.processes = []

    def start(self):
        (self.folder / "logs").mkdir(parents=True, exist_ok=True)
        env = {**os.environ, **build_env(self.settings, self.folder)}
        flags = subprocess.CREATE_NO_WINDOW if sys.platform.startswith("win") else 0
        for name, command in service_commands(self.root, self.dev):
            log = open(self.folder / "logs" / f"{name}.log", "ab")
            cwd = self.root / name if (self.dev and name != "web") else None
            env_for = {**env, "SERVICE_NAME": name}
            self.processes.append((name, subprocess.Popen(
                command, env=env_for, cwd=cwd, stdout=log, stderr=subprocess.STDOUT, creationflags=flags)))
        write_pids([[process.pid, Path(command[0]).stem] for (_, process), (_, command)
                    in zip(self.processes, service_commands(self.root, self.dev))], self.folder)

    def failed(self):
        return [name for name, process in self.processes if process.poll() is not None]

    def wait_until_ready(self, seconds=120):
        """True when the page answers 200 (the app reports 200 only when the gateway and all three games are up)."""
        deadline = time.time() + seconds
        while time.time() < deadline:
            if self.failed():
                return False
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{WEB_PORT}/api/health", timeout=3) as reply:
                    if reply.status == 200:
                        return True
            except (urllib.error.URLError, OSError):
                pass
            time.sleep(1)
        return False

    def stop(self):
        for _, process in self.processes:
            if process.poll() is None:
                process.terminate()
        for _, process in self.processes:
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill()
        self.processes = []
        try:
            pids_path(self.folder).unlink()
        except OSError:
            pass


# --- windows -----------------------------------------------------------------------------------------------------
def ask_settings(existing=None):
    """The first-run pop-up. Returns the settings dict, or None if the player closes it."""
    import tkinter as tk
    from tkinter import ttk

    existing = existing or {}
    root = tk.Tk()
    root.title("PlayHaven Arcade: first-time setup")
    root.resizable(False, False)
    frame = ttk.Frame(root, padding=16)
    frame.grid()
    values = {}

    def row(index, label, key, default="", secret=False, hint=""):
        ttk.Label(frame, text=label).grid(row=index, column=0, sticky="w", pady=3)
        var = tk.StringVar(value=str(existing.get(key, default)))
        ttk.Entry(frame, textvariable=var, width=44, show="*" if secret else "").grid(row=index, column=1, pady=3)
        if hint:
            ttk.Label(frame, text=hint, foreground="#666").grid(row=index, column=2, sticky="w", padx=6)
        values[key] = var

    ttk.Label(frame, text="The games need an AI model key. It is saved only on this computer.",
              wraplength=520).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 8))
    row(1, "Model key (required)", "LLM_API_KEY", secret=True)
    row(2, "Model name (required)", "LLM_MODEL", default="gpt-4o-mini")
    row(3, "Provider", "LLM_PROVIDER", default="openai")
    row(4, "Address (optional)", "LLM_BASE_URL", hint="leave empty for OpenAI")
    ttk.Separator(frame).grid(row=5, column=0, columnspan=3, sticky="ew", pady=8)
    ttk.Label(frame, text="Optional: an email account so 'Forgot password' can send mail.",
              wraplength=520).grid(row=6, column=0, columnspan=3, sticky="w")
    row(7, "Email address", "MAIL_USER")
    row(8, "App password", "MAIL_PASSWORD", secret=True, hint="not your normal password")
    row(9, "Mail server", "MAIL_HOST", default="smtp.gmail.com")
    status = tk.StringVar()
    ttk.Label(frame, textvariable=status, wraplength=520).grid(row=10, column=0, columnspan=3, sticky="w", pady=6)
    result = {}

    def current():
        return {key: var.get().strip() for key, var in values.items()}

    def on_test():
        status.set("Testing...")
        root.update_idletasks()
        data = current()
        ok, message = test_key(data["LLM_API_KEY"], data["LLM_BASE_URL"] or DEFAULT_BASE_URL)
        status.set(("OK: " if ok else "Problem: ") + message)

    def on_save():
        data = current()
        if not data["LLM_API_KEY"] or not data["LLM_MODEL"]:
            status.set("The model key and the model name are required.")
            return
        result.update(data)
        root.destroy()

    buttons = ttk.Frame(frame)
    buttons.grid(row=11, column=0, columnspan=3, sticky="e")
    ttk.Button(buttons, text="Test key", command=on_test).grid(row=0, column=0, padx=4)
    ttk.Button(buttons, text="Save and play", command=on_save).grid(row=0, column=1, padx=4)
    root.mainloop()
    return dict(result) or None


def run_window(arcade):
    """A small window that stays open while the arcade runs. Closing it stops everything."""
    import tkinter as tk
    from tkinter import ttk

    root = tk.Tk()
    root.title("PlayHaven Arcade")
    root.resizable(False, False)
    frame = ttk.Frame(root, padding=16)
    frame.grid()
    message = tk.StringVar(value="Starting the games... this can take about a minute.")
    ttk.Label(frame, textvariable=message, wraplength=360).grid(row=0, column=0, columnspan=2, pady=(0, 10))
    url = f"http://localhost:{WEB_PORT}"
    open_button = ttk.Button(frame, text="Open the arcade", command=lambda: webbrowser.open(url), state="disabled")
    open_button.grid(row=1, column=0, padx=4)
    ttk.Button(frame, text="Quit", command=root.destroy).grid(row=1, column=1, padx=4)

    def boot():
        stop_leftovers(arcade.folder)  # a previous run that was closed the hard way may still hold the ports
        time.sleep(1)
        busy = ports_in_use()
        if busy:
            ports = ", ".join(str(port) for port in busy)
            root.after(0, lambda: message.set(
                f"Port {ports} is already in use, so the arcade cannot start. Another copy may be running "
                "(for example the Docker version, or another PlayHaven window). Close it and start this again."))
            return
        arcade.start()
        ready = arcade.wait_until_ready()
        def done():
            if ready:
                message.set(f"The arcade is running at {url}. Close this window to stop the games.")
                open_button.config(state="normal")
                webbrowser.open(url)
            else:
                names = ", ".join(arcade.failed()) or "a service"
                message.set(f"{names} did not start. See the logs folder: {arcade.folder / 'logs'}")
        root.after(0, done)

    threading.Thread(target=boot, daemon=True).start()
    root.protocol("WM_DELETE_WINDOW", root.destroy)
    try:
        root.mainloop()
    finally:
        arcade.stop()


def main():
    dev = "--dev" in sys.argv
    folder = data_dir()
    settings = load_settings(folder)
    if not is_ready(settings) or "--settings" in sys.argv:
        chosen = ask_settings(settings)
        if not chosen:
            return 1
        settings.update(chosen)
    ensure_secrets(settings)
    save_settings(settings, folder)
    run_window(Arcade(settings, folder, dev=dev))
    return 0


if __name__ == "__main__":
    sys.exit(main())
