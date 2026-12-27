@echo off
setlocal
set "SDK_ROOT=%~dp0"
python "%SDK_ROOT%scripts\run_emulator.py" --gui %*
exit /b %ERRORLEVEL%
