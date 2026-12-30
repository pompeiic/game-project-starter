@echo off
cd /d "%~dp0"
where uv.exe >nul 2>nul || (
 echo Install uv from https://docs.astral.sh/uv/ and run again.
 pause
 exit /b 1
)
echo Studio Desk is starting. The first start downloads what it needs.
echo Later you can open it with its icon on the desktop or in the Start menu.
uv sync --locked --no-dev --inexact --quiet
if errorlevel 1 (
 pause
 exit /b 1
)
where uvw.exe >nul 2>nul || (
 uv run --locked --no-dev python studio.py
 exit /b
)
start "" /d "%TEMP%" uvw.exe run --no-project --python 3.12 "%~dp0open_desk.py"
