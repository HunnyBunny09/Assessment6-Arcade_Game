@echo off
cd /d "%~dp0"
docker start arcade-db arcade-redis arcade-mail >nul 2>&1
rem Optional restricted trace tool (Stage 11). Ignored if you have not created it.
docker start arcade-phoenix >nul 2>&1
start "Midnight Mansion (8301)" cmd /k "set SERVICE_NAME=mystery&& cd /d "%~dp0mystery" && .venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8301"
start "Fridge Wars (8302)" cmd /k "set SERVICE_NAME=kitchen&& cd /d "%~dp0kitchen" && .venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8302"
start "Quiz Showdown (8303)" cmd /k "set SERVICE_NAME=quiz&& cd /d "%~dp0quiz" && .venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8303"
start "Gateway (8300)" cmd /k "set SERVICE_NAME=gateway&& cd /d "%~dp0gateway" && .venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8300"
echo Started the gateway on 127.0.0.1:8300 and the games on 127.0.0.1:8301-8303.
echo Logs: logs\gateway.log, logs\mystery.log, logs\kitchen.log, logs\quiz.log
echo Close each window (or press Ctrl+C in it) to stop that service.
