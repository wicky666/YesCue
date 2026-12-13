@echo off
setlocal
rem Run the full schema checks even when Cursor only has Windows PowerShell on PATH.
set "genesisPwsh=%USERPROFILE%\.cache\codex-runtimes\codex-primary-runtime\dependencies\native\powershell\pwsh.exe"
if exist "%genesisPwsh%" goto run
set "genesisPwsh=%ProgramFiles%\PowerShell\7\pwsh.exe"
if exist "%genesisPwsh%" goto run
set "genesisPwsh="
for %%P in (pwsh.exe) do set "genesisPwsh=%%~$PATH:P"
if defined genesisPwsh goto run
echo Genesis requires PowerShell 7.4 or newer. Install it or add pwsh.exe to PATH. 1>&2
exit /b 1

:run
"%genesisPwsh%" -NoLogo -NoProfile -NonInteractive -File "%~dp0check-genesis.ps1"
exit /b %errorlevel%
