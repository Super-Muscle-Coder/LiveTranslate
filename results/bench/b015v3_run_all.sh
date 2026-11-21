#!/bin/bash
# B-015 v3: replay 4 bo v5dev-*-v3, moi bo 1 lan, tuan tu. Ghi tai nen CPU truoc moi luot. Khong ghi de log cu.
cd /e/LiveTranslate; R=results/bench
for k in vi en ru en-l2vi; do
  echo "== $k $(date +%T)"
  echo -n "background CPU % (5 samples x 1s, before run): "
  powershell -NoProfile -c "((Get-Counter '\Processor(_Total)\% Processor Time' -SampleInterval 1 -MaxSamples 5).CounterSamples | % { [math]::Round(\$_.CookedValue,1) }) -join ' '"
  bench/.venv/Scripts/python bench/main.py run --input $R/b015_orders/v3_order_$k.json > $R/b015v3_runs_$k.json 2> $R/b015v3_stderr_$k.txt; echo "exit $?"
done
echo DONE $(date +%T)
