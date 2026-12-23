@echo off
rem Starts the dashboard if it is not running, then opens http://127.0.0.1:4174 in the default browser.
python "%~dp0server.py" %*
if errorlevel 1 pause
