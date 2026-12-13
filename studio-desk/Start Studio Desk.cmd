@echo off
cd /d "%~dp0"
where uv.exe >nul 2>nul || (
 echo Install uv from https://docs.astral.sh/uv/ and run again.
 pause
 exit /b 1
)
powershell -NoProfile -Command "try { $r=Invoke-WebRequest -UseBasicParsing -TimeoutSec 2 http://127.0.0.1:45831/; if ($r.Content.Contains('<title>Studio Desk</title>')) {Start-Process 'http://127.0.0.1:45831/';exit 0} } catch {}; exit 1"
if not errorlevel 1 exit /b 0
echo Studio Desk is available at http://127.0.0.1:45831/ while this window is open.
uv run --locked --no-dev python studio.py
if errorlevel 1 pause
