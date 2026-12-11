@echo off
chcp 65001 >nul
title ProxyT Checker

:: Переходим в папку, где лежит этот bat-файл
cd /d "%~dp0"

:: Проверяем, что Python установлен
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Python не найден! Установите Python и добавьте его в PATH.
    pause
    exit /b 1
)

:: Запускаем скрипт
echo 🚀 Запуск ProxyT Checker...
echo.
python main.py

:: Открываем файл
if exist "work_proxy.txt" (
    start "" "work_proxy.txt"
) else (
    echo ⚠️ Файл work_proxy.txt не найден.
)

echo.
echo ==================================================
echo Нажмите SPACE чтобы отменить автозакрытие программы
echo.

:: Обратный отсчет с возможностью отмены через choice
:: /c C - ожидаем нажатие клавиши C (или SPACE, но choice не поддерживает SPACE напрямую)
:: /t 5 - таймаут 5 секунд
:: /d C - действие по умолчанию через 5 секунд (C = продолжить)
choice /c CQ /t 5 /d Q /m "Автозакрытие через"

if %errorlevel% equ 1 (
    echo.
    echo ✅ Автозакрытие отменено. Окно останется открытым.
    echo Нажмите любую клавишу для выхода...
    pause >nul
) else (
    echo.
    echo 🔒 Закрытие...
    timeout /t 1 >nul
)

exit