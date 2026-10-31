@echo off
rem Live Translate - ban chay thu (che do web). Dong cua so nay la tat engine.
rem Khong ghi gi ngoai thu muc "data" canh engine.exe.
cd /d "%~dp0"
"%~dp0engine.exe" --mode web --data-root "%~dp0data"
echo.
echo Engine da thoat voi ma %ERRORLEVEL%.
pause
