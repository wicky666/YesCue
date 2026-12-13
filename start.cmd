@echo off
setlocal
cd /d "%~dp0"
where uv >nul 2>&1
if errorlevel 1 (
  echo Install uv from https://docs.astral.sh/uv/ or open apps\web\public\demo.html offline.
  exit /b 1
)
uv run --locked --extra dev python scripts/start_local.py
exit /b %errorlevel%
