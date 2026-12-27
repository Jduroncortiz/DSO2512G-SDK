@echo off
setlocal
set "SDK_ROOT=%~dp0"
code "%SDK_ROOT%vscode\DSO2512G.code-workspace"
exit /b %ERRORLEVEL%
