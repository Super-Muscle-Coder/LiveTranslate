#!/bin/bash
# usage: b020_run_one.sh <name e.g. vi_off> <flag 0|1>  (never overwrites; one run only)
cd /e/LiveTranslate; R=results/bench; n=$1; f=$2
[ -e $R/b020_runs_$n.json ] && { echo "exists, abort"; exit 9; }
if [ "$f" = 1 ]; then export LT_SENTENCE_ASSEMBLY=1 LT_MODELS_DIR=/e/LiveTranslate_models; else unset LT_SENTENCE_ASSEMBLY; fi
bg(){ for t in 1 2; do r=$(powershell -NoProfile -c "try{((Get-Counter '\Processor(_Total)\% Processor Time' -SampleInterval 1 -MaxSamples 5).CounterSamples | % { [math]::Round(\$_.CookedValue,1) }) -join ' '}catch{'ERR'}"); [ "$r" != "ERR" ] && break; done; echo $r; }
echo "== $n flag=$f start $(date +%T)"
b=$(bg); echo "bg CPU before: $b"
avg=$(echo $b | awk '{s=0;for(i=1;i<=NF;i++)s+=$i; if(NF&&$1!="ERR")print s/NF; else print -1}')
echo "avg $avg"
if awk "BEGIN{exit !($avg>15)}"; then echo "high bg ($avg), wait 5 min"; sleep 300; b=$(bg); echo "bg CPU after wait: $b"; fi
rm -f $R/b020_stop_$n; powershell -NoProfile -File $R/b019b_sampler.ps1 -Out $R/b020_mem_$n.csv -StopFile $R/b020_stop_$n &
SP=$!
bench/.venv/Scripts/python bench/main.py run --input $R/b020_orders/order_$n.json > $R/b020_runs_$n.json 2> $R/b020_stderr_$n.txt; echo "exit $?"
touch $R/b020_stop_$n; wait $SP; rm -f $R/b020_stop_$n
echo "== $n done $(date +%T)"
