#!/bin/bash
# usage: b019_run_one.sh <order_name> <flag 0|1>   (never overwrites: aborts if outputs exist)
cd /e/LiveTranslate; R=results/bench; n=$1; f=$2
[ -e $R/b019_runs_$n.json ] && { echo "exists, abort"; exit 9; }
export LT_SENTENCE_ASSEMBLY=$f LT_MODELS_DIR=/e/LiveTranslate_models
bg(){ powershell -NoProfile -c "try{((Get-Counter '\Processor(_Total)\% Processor Time' -SampleInterval 1 -MaxSamples 5).CounterSamples | % { [math]::Round(\$_.CookedValue,1) }) -join ' '}catch{'ERR'}"; }
echo "== $n flag=$f start $(date +%T)"
b=$(bg); echo "bg CPU before: $b"
avg=$(echo $b | awk '{s=0;for(i=1;i<=NF;i++)s+=$i; if(NF&&$1!="ERR")print s/NF; else print -1}')
if [ "$(echo "$avg > 15" | bc 2>/dev/null || awk "BEGIN{print ($avg>15)}")" = "1" ]; then echo "high bg ($avg), wait 5 min"; sleep 300; b=$(bg); echo "bg CPU after wait: $b"; fi
rm -f $R/b019_stop_$n; powershell -NoProfile -File $R/b019_sampler.ps1 -Out $R/b019_mem_$n.csv -StopFile $R/b019_stop_$n &
SP=$!
bench/.venv/Scripts/python bench/main.py run --input $R/b019_orders/order_$n.json > $R/b019_runs_$n.json 2> $R/b019_stderr_$n.txt; echo "exit $?"
touch $R/b019_stop_$n; wait $SP; rm -f $R/b019_stop_$n
echo "== $n done $(date +%T)"
