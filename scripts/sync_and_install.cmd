@echo off
setlocal
cd /d "%~dp0.."
if not exist "%LOCALAPPDATA%\RodokmenSync" mkdir "%LOCALAPPDATA%\RodokmenSync"
set "LOG=%LOCALAPPDATA%\RodokmenSync\sync.log"
set "PY=python"
if exist "%LOCALAPPDATA%\Programs\Python\Python314\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python314\python.exe"
echo ==== %DATE% %TIME% ==== >> "%LOG%"
"%PY%" -I -X utf8 scripts\sync_upstream.py --commit --push >> "%LOG%" 2>&1
if errorlevel 1 (
  echo CHYBA: synchronizace se nezdarila ^(konflikty nebo chyba^) - zkontrolujte log a .upstream\konflikty. >> "%LOG%"
  exit /b 1
)
"%PY%" -I -X utf8 scripts\install_skill.py >> "%LOG%" 2>&1
if errorlevel 1 (
  echo CHYBA: instalace skillu se nezdarila. >> "%LOG%"
  exit /b 1
)
echo Hotovo. >> "%LOG%"
