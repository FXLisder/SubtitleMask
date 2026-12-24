@echo off
setlocal
cd /d "%~dp0"
py -3.12 -m venv .venv || goto error
.venv\Scripts\python.exe -m pip install --only-binary=:all: -r requirements-build.txt || goto error
.venv\Scripts\python.exe scripts\build.py || goto error
echo Ready: dist\SubtitleMask.exe
pause
exit /b 0
:error
echo Build failed. Check Windows x64, Python 3.12 and the message above.
pause
exit /b 1
