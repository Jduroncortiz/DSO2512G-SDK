@echo off
setlocal
set "SDK_ROOT=%~dp0"
python "%SDK_ROOT%scripts\build_firmware.py" --variant standard --clean %*
exit /b %ERRORLEVEL%
