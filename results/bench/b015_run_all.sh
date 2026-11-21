#!/bin/bash
# B-015: replay 4 bo v5dev-*, moi bo 2 lan (repeat_count 2), tuan tu. Khong ghi de log: ten tep co mau gio.
cd /e/LiveTranslate; R=results/bench
for k in vi en ru en-l2vi; do
  echo "== $k $(date +%T)"
  bench/.venv/Scripts/python bench/main.py run --input $R/b015_orders/order_$k.json > $R/b015_runs_$k.json 2> $R/b015_stderr_$k.txt; echo "exit $?"
done
echo DONE $(date +%T)
