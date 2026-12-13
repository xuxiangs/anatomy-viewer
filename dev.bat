@echo off
rem anatomy-viewer: local preview, rebuilds automatically after each save (this file is ASCII on purpose)
cd /d "%~dp0"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
  where python >nul 2>nul && set "PY=python"
)
if not defined PY (
  echo Python 3 was not found.
  echo Install Python 3 from python.org, or open "Anaconda Prompt", go to this folder and run:
  echo     python dev.py watch
  pause
  exit /b 1
)
%PY% -X utf8 dev.py watch
pause
