param($Label,$ProcId,$Expect)
$R='E:\LiveTranslate\results\bench'
$alive = if (Get-Process -Id $ProcId -ErrorAction SilentlyContinue) {'alive'} else {'DEAD'}
$done = (Get-ChildItem E:\LiveTranslate_work\out_b013 -Directory -ErrorAction SilentlyContinue | ? { $_.Name -like "$Expect*" -and (Test-Path "$($_.FullName)\run_manifest.json") }).Count
$f="$R\b013_log_$Label.txt"; $last = if (Test-Path $f) { (Get-Content $f -Tail 1) } else {''}
if ($last -and $last.Length -gt 160) { $last=$last.Substring(0,160) }
$age = if (Test-Path $f) { [int]((Get-Date)-(Get-Item $f).LastWriteTime).TotalMinutes } else { -1 }
# activity of the engine session log (count and age only, never content)
$sl = Get-ChildItem "E:\LiveTranslate_work\engine_data_b013_$Expect*" -Recurse -Filter "s2*.jsonl" -ErrorAction SilentlyContinue | sort LastWriteTime -desc | select -first 1
$slinfo = if ($sl) { "session_log_lines=$((Get-Content $sl.FullName | Measure-Object -Line).Lines) session_log_age_min=$([int]((Get-Date)-$sl.LastWriteTime).TotalMinutes)" } else { 'session_log=none' }
$free=[math]::Round((Get-PSDrive E).Free/1GB,1)
$line="$(Get-Date -f 'yyyy-MM-dd HH:mm:ss') $Label PID $ProcId $alive manifests_done=$done stderr_log_age_min=$age $slinfo E_free_GB=$free last=[$last]"
Add-Content $R\b013_progress.log $line; $line
