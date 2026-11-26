# B-019: every 1 s sample working set + private (commit) bytes + priority of engine replay process(es); stop when $StopFile exists.
param([string]$Out, [string]$StopFile)
"wall_ms,pid,ws_mb,commit_mb,priority" | Out-File $Out -Encoding ascii
while (-not (Test-Path $StopFile)) {
  $ps = Get-CimInstance Win32_Process -Filter "Name='python.exe'" | Where-Object { $_.CommandLine -match 'engine.main\.py|engine[\/]main\.py' -and $_.CommandLine -match 'replay' }
  foreach ($p in $ps) {
    $q = Get-Process -Id $p.ProcessId -ErrorAction SilentlyContinue
    if ($q) { ([string]::Format([Globalization.CultureInfo]::InvariantCulture, "{0},{1},{2:F1},{3:F1},{4}", [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds(), $q.Id, ($q.WorkingSet64/1MB), ($q.PrivateMemorySize64/1MB), $q.PriorityClass)) | Out-File $Out -Append -Encoding ascii }
  }
  Start-Sleep -Seconds 1
}
