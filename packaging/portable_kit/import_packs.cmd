@echo off
rem Dung: import_packs.cmd <thu_muc_chua_cac_goi_zip>
rem Nhap tung goi *.zip trong thu muc do vao "data" canh engine.exe.
setlocal enabledelayedexpansion
if "%~1"=="" (
  echo Dung: import_packs.cmd ^<thu_muc_chua_goi_zip^>
  exit /b 2
)
if not exist "%~1\*.zip" (
  echo Khong tim thay tep .zip nao trong "%~1"
  exit /b 2
)
set FAILED=0
for %%F in ("%~1\*.zip") do (
  echo === Nhap %%~nxF
  "%~dp0engine.exe" --mode cli --data-root "%~dp0data" import-pack --archive_path "%%~fF"
  if errorlevel 1 set FAILED=1
  echo.
)
if "!FAILED!"=="1" (echo CO GOI NHAP LOI, xem dong ket qua o tren.) else (echo Da nhap xong.)
exit /b !FAILED!
