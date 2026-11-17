#!/bin/bash
cd /e/LiveTranslate; R=results/bench
for n in T-suit D-vi-t1 D-vi-t2 D-vi-t3 D-vi-t4 T-read; do
  echo "== $n $(date +%T)"; bench/.venv/Scripts/python bench/main.py summarize --input $R/b013_summary_orders/order_$n.json > $R/b013_summary_out_$n.json 2> $R/b013_summary_err_$n.txt; echo "exit $?"
done; echo DONE $(date +%T)
