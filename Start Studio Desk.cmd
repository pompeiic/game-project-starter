@echo off
setlocal
cd /d "%~dp0"
where uv.exe >nul 2>nul || (
 echo Studio Desk needs uv to download Python and its locked dependencies.
 choice /m "Install uv with Windows Package Manager"
 if errorlevel 2 exit /b 1
 winget install --id astral-sh.uv --exact --source winget
 echo Open a new terminal or restart Explorer and run Start Studio Desk again.
 pause
 exit /b
)
call "%~dp0studio-desk\Start Studio Desk.cmd"
