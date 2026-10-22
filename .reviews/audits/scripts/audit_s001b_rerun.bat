@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
title Audit S-001b - chay lai phep do (khoang 45-55 phut)
cd /d "%~dp0..\..\.."
set "ROOT=%CD%"
set "PY=%ROOT%\scripts\survey\.venv\Scripts\python.exe"
set "S=%ROOT%\scripts\survey"
set "OUT=%ROOT%\.reviews\audits\scripts\s001b_rerun_out"
if not exist "%OUT%" mkdir "%OUT%"
echo ==== AUDIT S-001b ==== > "%OUT%\env_check.txt"
echo Bat dau: %DATE% %TIME% >> "%OUT%\env_check.txt"
echo.
echo DIEU KIEN: cam sac, Power mode = Best performance, dong Edge/Visual Studio, tam dung OneDrive.
echo CHAY TRONG WINDOWS TERMINAL (khong phai cmd cu). Khong bam vao cua so, khong dung may (45-55 phut).
echo Nhan phim bat ky de bat dau.
pause >nul

echo [1/5] Kiem tinh trang may va ket qua cua agent
powershell -NoProfile -Command "Add-Type -AssemblyName System.Windows.Forms; 'PowerLineStatus=' + [System.Windows.Forms.SystemInformation]::PowerStatus.PowerLineStatus; 'Overlay AC=' + (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Power\User\PowerSchemes').ActiveOverlayAcPowerScheme" >> "%OUT%\env_check.txt" 2>&1
git status --short > "%OUT%\git_status.txt" 2>&1
"%PY%" -m pip check > "%OUT%\pip_check.txt" 2>&1
"%PY%" "%S%\verify_models.py" > "%OUT%\verify_models.txt" 2>&1
"%PY%" -c "import json;[print(f, sum(1 for _ in open(r'%ROOT%\results\survey\\'+f,encoding='utf-8'))) for f in ('s001b_asr_threads.jsonl','s001b_mt_threads.jsonl','s001b_concurrent_threads.jsonl')]" > "%OUT%\line_counts.txt" 2>&1

echo [2/5] Chay lai ASR (3 cau hinh x 3 lan)
for %%R in (1 2 3) do (
  for %%C in (zipformer_vi:P4:2 zipformer_vi:P4:3 zipformer_vi:E4:2) do (
    for /f "tokens=1,2,3 delims=:" %%a in ("%%C") do (
      echo   asr %%a %%b %%c lan %%R
      "%PY%" "%S%\s001b_asr_threads.py" child %%a %%b %%c > "%OUT%\asr_%%a_%%b_%%c_run%%R.json" 2> "%OUT%\asr_%%a_%%b_%%c_run%%R.err"
      timeout /t 30 /nobreak >nul
    )
  )
)

echo [3/5] Chay lai MT (3 cau hinh x 3 lan)
for %%R in (1 2 3) do (
  echo   mt P4 4 default lan %%R
  "%PY%" "%S%\s001b_mt_threads.py" child P4 4 default > "%OUT%\mt_P4_4_default_run%%R.json" 2> "%OUT%\mt_P4_4_default_run%%R.err"
  timeout /t 30 /nobreak >nul
  echo   mt E4 2 default lan %%R
  "%PY%" "%S%\s001b_mt_threads.py" child E4 2 default > "%OUT%\mt_E4_2_default_run%%R.json" 2> "%OUT%\mt_E4_2_default_run%%R.err"
  timeout /t 30 /nobreak >nul
  echo   mt P4 2 PASSIVE lan %%R
  cmd /c "set OMP_WAIT_POLICY=PASSIVE&& "%PY%" "%S%\s001b_mt_threads.py" child P4 2 OMP_WAIT_POLICY=PASSIVE" > "%OUT%\mt_P4_2_PASSIVE_run%%R.json" 2> "%OUT%\mt_P4_2_PASSIVE_run%%R.err"
  timeout /t 30 /nobreak >nul
)

echo [4/5] Chay lai do dong thoi (4 cau hinh x 3 lan)
for %%R in (1 2 3) do (
  for %%C in (1:3:P4 2:1:P4 2:2:P4 1:3:E4) do (
    for /f "tokens=1,2,3 delims=:" %%a in ("%%C") do (
      echo   conc asr=%%a mt=%%b %%c lan %%R
      "%PY%" "%S%\s001b_concurrent_threads.py" child %%a %%b %%c default rerun%%R > "%OUT%\conc_%%a_%%b_%%c_run%%R.json" 2> "%OUT%\conc_%%a_%%b_%%c_run%%R.err"
      timeout /t 30 /nobreak >nul
    )
  )
)

echo [5/5] Phep can: ep tai nen cao, co noisy_baseline phai bat duoc
start "" /b "%PY%" "%ROOT%\.reviews\audits\scripts\hog.py" 10 200
timeout /t 5 /nobreak >nul
"%PY%" "%S%\s001b_mt_threads.py" child P4 2 default > "%OUT%\bite_noisy.json" 2> "%OUT%\bite_noisy.err"
timeout /t 90 /nobreak >nul

echo Tong hop...
"%PY%" "%ROOT%\.reviews\audits\scripts\summarize_audit_s001b.py" "%OUT%" "%ROOT%\results\survey" > "%OUT%\summary_console.txt" 2>&1
"%PY%" -c "import json;r=json.load(open(r'%OUT%\bite_noisy.json',encoding='utf-8'));print('BITE noisy_baseline=',r.get('noisy_baseline'),'baseline_cpu_pct=',r.get('baseline_cpu_pct'),'baseline_wait_seconds=',r.get('baseline_wait_seconds'))" >> "%OUT%\summary.txt" 2>&1
echo.
echo XONG. Gui noi dung thu muc: %OUT%
echo (toi thieu: summary.txt, env_check.txt, git_status.txt, pip_check.txt, verify_models.txt, line_counts.txt)
echo Ket thuc: %DATE% %TIME% >> "%OUT%\env_check.txt"
pause
