@echo off
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0sync-and-export.ps1" %*
if errorlevel 1 (
    echo.
    echo [ERROR] Sync failed.
    pause
    exit /b 1
)
echo.
echo [OK] Sync and packwiz refresh complete.
pause
