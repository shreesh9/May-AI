@echo off
setlocal
cd /d "%~dp0"
if not exist ".toolchain\webview2" mkdir ".toolchain\webview2"
set "WEBVIEW2_USER_DATA_FOLDER=%~dp0.toolchain\webview2"
set "EXE=%~dp0apps\desktop\src-tauri\target\x86_64-pc-windows-gnu\debug\may-ai-desktop.exe"
if not exist "%EXE%" (
    echo May AI desktop binary not built yet. Run cargo build in apps\desktop\src-tauri first.
    pause
    exit /b 1
)
powershell -NoProfile -WindowStyle Hidden -Command "if (-not (Get-NetTCPConnection -LocalPort 1420 -State Listen -ErrorAction SilentlyContinue)) { Start-Process -FilePath 'cmd.exe' -ArgumentList '/c','npm run dev' -WorkingDirectory '%~dp0apps\desktop' -WindowStyle Hidden }; Start-Sleep -Milliseconds 900; Start-Process -FilePath '%EXE%'"
exit /b 0
