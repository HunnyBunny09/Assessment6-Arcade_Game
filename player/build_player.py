"""Builds the Player build into dist/PlayHavenArcade (Windows or Linux, whichever system this runs on).

    python player/build_player.py            # everything
    python player/build_player.py --only web # one part: web, launcher, mystery, kitchen, quiz, gateway

Needs: Python 3.12 (with tkinter), Node.js 22 and internet access (to install the libraries). Each service gets its own
build environment under build/venvs because their libraries are not meant to be installed together.
The result is a folder, not an installer: player/installer.iss (Windows) and player/make_deb.sh (Linux) pack it.
"""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
OUT = ROOT / "dist" / "PlayHavenArcade"
WIN = sys.platform.startswith("win")
EXE = ".exe" if WIN else ""
SEP = ";" if WIN else ":"
SERVICES = ["mystery", "kitchen", "quiz", "gateway"]

# Libraries that load files or modules by name at run time, so PyInstaller must be told to include all of them.
COLLECT = {
    "gateway": ["argon2", "_argon2_cffi_bindings", "email_validator"],
    "mystery": ["langchain", "langchain_core", "langchain_openai", "langgraph", "tiktoken", "tiktoken_ext"],
    "kitchen": ["crewai", "litellm", "tiktoken", "tiktoken_ext"],
    "quiz": ["google.adk", "google.genai", "litellm", "tiktoken", "tiktoken_ext"],
}
HIDDEN = {"gateway": ["sqlalchemy.dialects.sqlite", "memstore"]}
DATA = {"mystery": [("mystery/data", "data")]}


def run(command, **kwargs):
    print(">", " ".join(str(part) for part in command), flush=True)
    subprocess.run([str(part) for part in command], check=True, **kwargs)


def venv_python(name):
    folder = BUILD / "venvs" / name
    python = folder / ("Scripts/python.exe" if WIN else "bin/python")
    if not python.exists():
        run([sys.executable, "-m", "venv", folder])
    return python


def build_service(name):
    python = venv_python(name)
    run([python, "-m", "pip", "install", "--upgrade", "pip"])
    run([python, "-m", "pip", "install", "-r", ROOT / name / "requirements.txt", "pyinstaller"])
    command = [python, "-m", "PyInstaller", "--noconfirm", "--onedir", "--name", name,
               "--distpath", BUILD / "services", "--workpath", BUILD / "work" / name, "--specpath", BUILD / "work",
               "--paths", ROOT / name, "--paths", ROOT / "shared", "--paths", ROOT / "harness",
               "--collect-submodules", "uvicorn"]
    for package in COLLECT.get(name, []):
        command += ["--collect-all", package]
    for module in HIDDEN.get(name, []):
        command += ["--hidden-import", module]
    for source, target in DATA.get(name, []):
        command += ["--add-data", f"{ROOT / source}{SEP}{target}"]
    run(command + [ROOT / "player" / "service_entry.py"], cwd=ROOT)


def build_launcher():
    python = venv_python("launcher")
    run([python, "-m", "pip", "install", "pyinstaller"])
    run([python, "-c", "import tkinter"])  # fails early with a clear message if this Python has no tkinter
    run([python, "-m", "PyInstaller", "--noconfirm", "--onedir", "--windowed", "--name", "PlayHavenArcade",
         "--distpath", BUILD / "launcher", "--workpath", BUILD / "work" / "launcher", "--specpath", BUILD / "work",
         ROOT / "player" / "launcher.py"], cwd=ROOT)


def build_web():
    web = ROOT / "web"
    npm = "npm.cmd" if WIN else "npm"
    run([npm, "ci"], cwd=web)
    run([npm, "run", "build"], cwd=web)


def assemble():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(BUILD / "launcher" / "PlayHavenArcade", OUT)
    for name in SERVICES:
        shutil.copytree(BUILD / "services" / name, OUT / "services" / name)
    shutil.copytree(ROOT / "web" / ".output", OUT / "web")
    node = OUT / "node"
    node.mkdir()
    shutil.copy2(shutil.which("node"), node / f"node{EXE}")
    (OUT / "README.txt").write_text(
        "PlayHaven Arcade (Player build).\nStart PlayHavenArcade" + EXE + " . Your games, accounts and settings are kept in\n"
        "your own user folder, not here, so updating or reinstalling does not delete them.\n", encoding="utf-8")
    # The player build must hold no key, no test accounts and no developer data.
    for forbidden in (".env", "settings.json", "arcade.sqlite"):
        found = list(OUT.rglob(forbidden))
        if found:
            raise SystemExit(f"Refusing to ship {forbidden}: {found[0]}")
    print("Built", OUT)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", choices=["web", "launcher", *SERVICES])
    args = parser.parse_args()
    steps = {"web": build_web, "launcher": build_launcher, **{n: (lambda n=n: build_service(n)) for n in SERVICES}}
    if args.only:
        steps[args.only]()
        return
    for step in steps.values():
        step()
    assemble()


if __name__ == "__main__":
    os.chdir(ROOT)
    main()
