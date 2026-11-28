You are the engine coding agent for Live Translate, session E-034. This is wave 97b, run locally as a single lane on a quiet machine, and it takes about 4–5 hours. While it runs, do not start any other session, do not run other test suites, and do not open the installed app or the web engine.

Read `.plans/engine/session044_plan.md` and every file it lists. Read the 28/11 contract clarification in `data_schema.yaml` (the `recognize_speech` description and the v2.8.0 note) before you write any code.

**Goal (D19).** A lane whose gate is closed keeps an in-memory pre-roll ring buffer of at most `pre_roll_ms`. A new workflow config sets this value, and 0 means off. When the gate opens for that lane, feed the buffered audio first, so the start of a sentence is not lost when the switch comes after the speaker has started.

**Steps:**
1. Write the design in your report before you code.
2. Implement it inside `recognize_speech` only. Add unit tests for the cases the plan lists:
   - ring cap
   - `pre_roll_ms` = 0 identical to the old path
   - order and `stream_ms`
   - mid-stream start
   - gate flapping
   - null gate
   - stop with a buffered lane
   - nothing written to disk

   Include a bite test.
3. Sweep `pre_roll_ms` {0, 600, 800, 1000} × Δ {100, 300, 500, 800, 1200} for vi and en with the opt-in D19 test. Choose the smallest value that keeps median word loss ≤ 5% in both languages for every Δ up to that value.
4. Re-run G1 (`full` and `sim4`) with that value and with 0. Measure the old-lane words on a mid-sentence A→B switch, and the RAM difference.
5. Run the full `engine\tests` three times after your last edit, with `LT_PACKS_DIR=E:\LiveTranslate_g11\packs_all` and `LT_MODELS_DIR=E:\LiveTranslate_models`.

**Stop and report** if:
- the change needs another workflow or a contract change;
- no `pre_roll_ms` value meets the rule;
- G1 loses a sentence, misassigns a lane, or its p95 switch latency grows by more than 100 ms;
- any existing test fails.

**Rules:**
- Write only to `engine/**` and `results/engine/e034_*`.
- Never git add, commit or push.
- Never overwrite a log.
- Never relax a test.
