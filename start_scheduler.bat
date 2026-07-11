@echo off
cd /d "%~dp0"
title semiconductor-alert scheduler
"venv\Scripts\python.exe" t13_scheduler.py 10
