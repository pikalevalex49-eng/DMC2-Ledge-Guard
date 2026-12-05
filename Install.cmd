@echo off
setlocal
where py >nul 2>nul
if errorlevel 1 goto python
py -3 "%~dp0patch.py" %*
goto end
:python
python "%~dp0patch.py" %*
:end
set "result=%errorlevel%"
pause
exit /b %result%