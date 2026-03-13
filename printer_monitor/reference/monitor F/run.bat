@echo off
chcp 65001 > nul
title Мониторинг принтеров Flashforge

echo Запуск мониторинга...
echo Нажмите Ctrl+C для остановки
echo.

:loop
cls
python monitor.py
echo.
echo Обновление через 5 секунд...
ping -n 6 127.0.0.1 > nul
goto loop