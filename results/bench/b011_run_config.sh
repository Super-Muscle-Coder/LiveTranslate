#!/bin/bash
# usage: b011_run_config.sh <ms>   (runs from the temp tree; edits only the one vad_min_silence_ms line there)
ms=$1; WT=/e/LiveTranslate_work/wt_b011; R=/e/LiveTranslate/results/bench
sed -i "s/^vad_min_silence_ms = .*/vad_min_silence_ms = $ms/" $WT/engine/workflows/recognize_speech/configs.toml
git -C $WT diff > $R/b011_gitdiff_sil$ms.txt; git -C $WT diff --stat >> $R/b011_gitdiff_sil$ms.txt
cd $WT
for ds in v3dev-t1 v3dev-t2 v3dev-t3 v3dev-t4 ds-clean; do
  echo "== $ds $(date +%T)"
  bench/.venv/Scripts/python bench/main.py run --input $R/b011_orders/order_sil${ms}_$ds.json > $R/b011_runs_sil${ms}_$ds.json 2> $R/b011_stderr_sil${ms}_$ds.txt; echo "exit $?"
done
echo DONE $(date +%T)
