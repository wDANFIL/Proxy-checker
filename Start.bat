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

:: Обратный отсчет с возможностью отмены через PowerShell
powershell -NoProfile -Command ^
"$seconds = 5; "^
"for ($i = $seconds; $i -gt 0; $i--) { "^
"    Write-Host \"`rНажмите SPACE чтобы отменить автозакрытие программы... $i\" -NoNewline -ForegroundColor Yellow; "^
"    if ([System.Console]::KeyAvailable) { "^
"        $key = [System.Console]::ReadKey($true); "^
"        if ($key.Key -eq [System.ConsoleKey]::Spacebar) { "^
"            Write-Host \"`n✅ Автозакрытие отменено. Окно останется открытым.\" -ForegroundColor Green; "^
"            Write-Host \"Нажмите любую клавишу для выхода...\"; "^
"            $null = $Host.UI.RawUI.ReadKey('NoEcho,IncludeKeyDown'); "^
"            exit 0; "^
"        } "^
"    } "^
"    Start-Sleep 1; "^
"}; "^
"Write-Host \"`n🔒 Закрытие через 5 секунд...\" -ForegroundColor Red; "^
"Start-Sleep 1; "^
"exit 0"

:: Если PowerShell завершился с кодом 0 (отмена), паузим
pause >nul
exit