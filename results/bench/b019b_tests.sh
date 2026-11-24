cd /e/LiveTranslate
unset LT_PACKS_DIR LT_MODELS_DIR
for i in 1 2 3; do
bench/.venv/Scripts/python -m pytest bench/tests/contract bench/tests/build_pack -q > results/bench/b019b_tests_prefix_$i.txt 2>&1
bench/.venv/Scripts/python -m pytest bench/tests -q > results/bench/b019b_tests_clean_$i.txt 2>&1
done; echo TESTSDONE
