@echo off
setlocal
where py >nul 2>nul
if errorlevel 1 goto python
py -3 -B "%~dp0update.py" %*
goto done
:python
where python >nul 2>nul
if errorlevel 1 (
    echo Python 3.11 or later is required. Install Python and add it to PATH. 1>&2
    set "result=1"
    goto finish
)
python -B "%~dp0update.py" %*
:done
set "result=%errorlevel%"
:finish
if "%~1"=="" (
    echo Press any key to close this window.
    pause >nul
)
exit /b %result%
