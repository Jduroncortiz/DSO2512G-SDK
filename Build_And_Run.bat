@echo off
setlocal
set "SDK_ROOT=%~dp0"
python "%SDK_ROOT%scripts\build_firmware.py" --variant standard %*
if errorlevel 1 (
    echo.
    echo BUILD FAILED — refusing to launch stale firmware in emulator.
    exit /b %ERRORLEVEL%
)
python "%SDK_ROOT%scripts\run_emulator.py" --variant standard --gui
exit /b %ERRORLEVEL%
