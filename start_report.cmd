@echo off
cd /d "%~dp0"
set "RECORD_FILE=%~dp0reports\calls.jsonl"
echo Model calls will be written to %RECORD_FILE%
call "%~dp0start_dev.cmd"
