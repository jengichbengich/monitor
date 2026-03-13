@echo off
chcp 65001 >nul
title 🖨️ Creality Printer Monitor (Rich)
cd /d "C:\Users\uncno\Desktop\Е\monitor"

:: Проверяем установлен ли rich
python -c "import rich" 2>nul
if errorlevel 1 (
    echo ❌ Библиотека Rich не установлена!
    echo.
    echo Установка Rich...
    pip install rich
    echo.
    echo ✅ Готово! Запускаем монитор...
)

:: Запускаем rich монитор
python rich_monitor.py

:: Если произошла ошибка, показываем её
if errorlevel 1 (
    echo.
    echo ❌ Произошла ошибка!
    pause
)