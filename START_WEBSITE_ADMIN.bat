@echo off
title YUKSAK ACADEMY - WEB SERVER & ADMIN
echo ========================================================
echo YUKSAK ACADEMY Web Server starting...
echo.
echo Website: http://localhost:5000
echo Admin access: configured via .env (ADMIN_USER / ADMIN_PASS / ADMIN_KEY)
echo ========================================================
echo.
timeout /t 2 >nul
start http://localhost:5000
python website/app.py
pause
