@echo off
setlocal
cd /d "%~dp0"
if not exist ".toolchain\webview2" mkdir ".toolchain\webview2"
set "WEBVIEW2_USER_DATA_FOLDER=%~dp0.toolchain\webview2"
set "EXE=%~dp0apps\desktop\src-tauri\target\x86_64-pc-windows-gnu\debug\may-ai-desktop.exe"
if exist "%EXE%" (
    start "MAY AI" "%EXE%"
) else (
    echo May AI desktop binary not built yet.
    pause
)
