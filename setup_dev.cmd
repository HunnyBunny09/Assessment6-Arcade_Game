@echo off
rem Creates one Python 3.12 virtual environment per service, installs its libraries, and tells it where shared\ and harness\ are.
cd /d "%~dp0"
for %%S in (gateway mystery kitchen quiz) do (
  echo === %%S ===
  if not exist "%%S\.venv\Scripts\python.exe" py -3.12 -m venv "%%S\.venv"
  "%%S\.venv\Scripts\python.exe" -m pip install -r "%%S\requirements.txt"
  > "%%S\.venv\Lib\site-packages\arcade_shared.pth" echo %~dp0shared
  >> "%%S\.venv\Lib\site-packages\arcade_shared.pth" echo %~dp0harness
)
echo Done. Next: copy .env.example to .env, fill it in, then run start_dev.cmd
