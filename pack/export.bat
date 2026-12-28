@echo off
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0sync-and-export.ps1" -Export %*
if errorlevel 1 (
    echo.
    echo [ERROR] Export failed.
    pause
    exit /b 1
)
echo.
echo [OK] Command completed. See the export or preview details above.
pause
