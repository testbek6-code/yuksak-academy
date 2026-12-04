@echo off
echo [1/2] Проверка и установка Flask...
pip install flask
echo.
echo [2/2] Запуск сервера YUKSAK ACADEMY...
echo.
echo ========================================================
echo САЙТ: http://localhost:5000
echo АДМИН-ДОСТУП: через секретный вход из .env (ADMIN_USER / ADMIN_PASS / ADMIN_KEY)
echo ========================================================
echo.
start http://localhost:5000
python app.py
pause
