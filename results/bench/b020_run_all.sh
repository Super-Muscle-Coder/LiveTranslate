#!/bin/bash
cd /e/LiveTranslate
for k in vi en ru; do bash results/bench/b020_run_one.sh ${k}_off 0; bash results/bench/b020_run_one.sh ${k}_on 1; done
echo ALLDONE
