@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
title Audit S-001 - chay lai phep do (khoang 75-90 phut)
cd /d "%~dp0..\..\.."
set "ROOT=%CD%"
set "PY=%ROOT%\scripts\survey\.venv\Scripts\python.exe"
set "S=%ROOT%\scripts\survey"
set "OUT=%ROOT%\.reviews\audits\scripts\s001_rerun_out"
if not exist "%OUT%" mkdir "%OUT%"
echo ==== AUDIT S-001 ==== > "%OUT%\env_check.txt"
echo Bat dau: %DATE% %TIME% >> "%OUT%\env_check.txt"
echo.
echo DIEU KIEN: cam sac, Power mode = Best performance, dong Edge/Visual Studio, tam dung OneDrive.
echo Khong dung may trong luc chay (75-90 phut). Nhan phim bat ky de bat dau.
pause >nul

echo [1/5] Kiem tinh trang may va ket qua cua agent
powershell -NoProfile -Command "Add-Type -AssemblyName System.Windows.Forms; 'PowerLineStatus=' + [System.Windows.Forms.SystemInformation]::PowerStatus.PowerLineStatus; 'Overlay AC=' + (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Power\User\PowerSchemes').ActiveOverlayAcPowerScheme" >> "%OUT%\env_check.txt" 2>&1
git status --short > "%OUT%\git_status.txt" 2>&1
"%PY%" -m pip check > "%OUT%\pip_check.txt" 2>&1
"%PY%" "%S%\verify_models.py" > "%OUT%\verify_models.txt" 2>&1
findstr /c:"load_failed" "%ROOT%\results\survey\s001_asr_speed.jsonl" "%ROOT%\results\survey\s001_mt_speed.jsonl" "%ROOT%\results\survey\s001_concurrent.jsonl" > "%OUT%\load_failed_grep.txt" 2>&1
"%PY%" -c "import json;[print(f, sum(1 for _ in open(r'%ROOT%\results\survey\\'+f,encoding='utf-8'))) for f in ('s001_asr_speed.jsonl','s001_mt_speed.jsonl','s001_concurrent.jsonl','s001_models.jsonl','s001_env.jsonl')]" > "%OUT%\line_counts.txt" 2>&1

echo [2/5] Chay lai ASR (5 cau hinh x 3 lan)
for %%R in (1 2 3) do (
  for %%C in (zipformer_vi:E4:1 zipformer_vi:E4:4 parakeet_tdt_0.6b_v2:E4:2 phowhisper_small_ct2:E4:1 moonshine_base_en:P4:1) do (
    for /f "tokens=1,2,3 delims=:" %%a in ("%%C") do (
      echo   asr %%a %%b %%c lan %%R
      "%PY%" "%S%\bench_asr.py" child %%a %%b %%c > "%OUT%\asr_%%a_%%b_%%c_run%%R.json" 2> "%OUT%\asr_%%a_%%b_%%c_run%%R.err"
      timeout /t 45 /nobreak >nul
    )
  )
)

echo [3/5] Chay lai MT (3 cau hinh x 3 lan)
for %%R in (1 2 3) do (
  for %%C in (envit5:vi-en:E4:1 envit5:en-vi:E4:2 opus_mt:en-vi:P4:1) do (
    for /f "tokens=1,2,3,4 delims=:" %%a in ("%%C") do (
      echo   mt %%a %%b %%c %%d lan %%R
      "%PY%" "%S%\bench_mt.py" child %%a %%b %%c %%d > "%OUT%\mt_%%a_%%b_%%c_%%d_run%%R.json" 2> "%OUT%\mt_%%a_%%b_%%c_%%d_run%%R.err"
      timeout /t 30 /nobreak >nul
    )
  )
)

echo [4/5] Chay lai do dong thoi (3 cau hinh x 3 lan)
for %%R in (1 2 3) do (
  for %%C in (2:1:E4 3:2:E4 3:1:P4) do (
    for /f "tokens=1,2,3 delims=:" %%a in ("%%C") do (
      echo   conc asr=%%a mt=%%b %%c lan %%R
      "%PY%" "%S%\bench_concurrent.py" child %%a %%b %%c > "%OUT%\conc_%%a_%%b_%%c_run%%R.json" 2> "%OUT%\conc_%%a_%%b_%%c_run%%R.err"
      timeout /t 30 /nobreak >nul
    )
  )
)

echo [5/5] Phep can: ep tai nen cao, co noisy_baseline phai bat duoc
start "" /b "%PY%" "%ROOT%\.reviews\audits\scripts\hog.py" 10 200
timeout /t 5 /nobreak >nul
"%PY%" "%S%\bench_mt.py" child opus_mt vi-en P4 1 > "%OUT%\bite_noisy.json" 2> "%OUT%\bite_noisy.err"
timeout /t 90 /nobreak >nul

echo Tong hop...
"%PY%" "%ROOT%\.reviews\audits\scripts\summarize_audit.py" "%OUT%" "%ROOT%\results\survey" > "%OUT%\summary_console.txt" 2>&1
"%PY%" -c "import json;r=json.load(open(r'%OUT%\bite_noisy.json',encoding='utf-8'));print('BITE noisy_baseline=',r.get('noisy_baseline'),'baseline_cpu_pct=',r.get('baseline_cpu_pct'))" >> "%OUT%\summary.txt" 2>&1
echo.
echo XONG. Gui noi dung thu muc: %OUT%
echo (toi thieu: summary.txt, env_check.txt, git_status.txt, pip_check.txt, verify_models.txt, line_counts.txt)
echo Ket thuc: %DATE% %TIME% >> "%OUT%\env_check.txt"
pause
