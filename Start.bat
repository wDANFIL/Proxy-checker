@echo off
title ProxyT Checker

:: Переходим в папку, где лежит этот bat-файл
cd /d "%~dp0"

:: Проверка наличия Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python ne nayden! Ustanovite Python i dobavte ego v PATH.
    pause
    exit /b 1
)

echo.
echo [1/3] Zapusk proverki proksi...
echo.
python main.py

echo.
echo [2/3] Otkrytie faila work_proxy.txt...
if exist "work_proxy.txt" (
    start "" "work_proxy.txt"
) else (
    echo [WARNING] Fail work_proxy.txt ne nayden!
)

echo.
echo [3/3] Zavershenie raboty...
echo.

:: Надежный обратный отсчет на PowerShell (одной строкой). 
:: Поддерживает пробел (Spacebar) или клавишу C для отмены.
powershell -NoProfile -Command "$s=5; for($i=$s;$i -gt 0;$i--){Write-Host \"`rZakroetsya cherez $i sek. Nazhmite SPACE ili C dlya otmeny...\" -NoNewline -ForegroundColor Cyan; if([console]::KeyAvailable){$k=[console]::ReadKey($true); if($k.Key -eq 'Spacebar' -or $k.Key -eq 'C'){Write-Host \"`n[OK] Avtozakrytie otmeneno. Nazhmite lyubuyu klavishu dlya vyhoda.\" -ForegroundColor Green; $host.UI.RawUI.ReadKey('NoEcho,IncludeKeyDown') | Out-Null; exit 1}}; Start-Sleep 1}; Write-Host \"`n[!] Zakrytie okna...\" -ForegroundColor Red; Start-Sleep 1; exit 0"

:: Если PowerShell вернул код 1 (была нажата клавиша отмены), мы просто выходим из батника, оставляя окно открытым (благодаря паузе внутри PowerShell).
:: Если вернул 0 (время вышло), окно закроется следующей командой.
exit