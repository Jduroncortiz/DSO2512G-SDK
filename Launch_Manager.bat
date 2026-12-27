@echo off
setlocal
set "SDK_ROOT=%~dp0"
python "%SDK_ROOT%scripts\sdk_gui.py" %*
exit /b %ERRORLEVEL%
