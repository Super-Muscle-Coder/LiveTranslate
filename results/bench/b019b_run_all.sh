#!/bin/bash
cd /e/LiveTranslate
for k in vi en ru en-l2vi; do bash results/bench/b019b_run_one.sh ${k}_on 1; done
echo ALLDONE
