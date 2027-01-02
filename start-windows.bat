@echo off
cd /d "%~dp0"
title Miscreant
set PY=
py -3 --version >nul 2>&1 && set PY=py -3
if not defined PY python --version >nul 2>&1 && set PY=python
if not defined PY (
  echo Python is missing. In PowerShell run:  winget install Python.Python.3.12
  echo Then close this window and double-click start-windows.bat again.
  pause
  exit /b 1
)
rem Use the copy beside the app; else the one on PATH; else download one
if not exist "%~dp0llama\" (
  where llama-server >nul 2>&1 && goto ready
  echo Fetching llama.cpp, first run only...
  %PY% get_llama.py
)
for /f "delims=" %%F in ('dir /b /s "%~dp0llama\llama-server.exe" 2^>nul') do set "LLAMADIR=%%~dpF"
if not defined LLAMADIR (
  echo llama.cpp could not be set up. Check your internet, delete the llama folder if there is one, and try again.
  pause
  exit /b 1
)
set "PATH=%LLAMADIR%;%PATH%"
:ready
set "MODELS=%USERPROFILE%\Documents\Miscreant Models"
if not exist "%MODELS%" mkdir "%MODELS%"
start "" /b cmd /c "timeout /t 3 >nul & start http://127.0.0.1:8080"
echo Miscreant is running. Keep this window open. Close it to quit.
%PY% local.py "%MODELS%"
pause
