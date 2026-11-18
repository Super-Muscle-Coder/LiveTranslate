# Audit D-3 (engine, assess_machine: Vietnamese-accented English finalize tiers) — 18/11/2026

**Conclusion: PASS with notes.**

- Scope: `git diff --stat` touches only `engine/workflows/assess_machine/*`, `engine/tests/e2e/{machine_support,test_e2e_web}.py`, the new test `test_d3_finalize_overrides.py` and `results/engine/d3_report.md`. Contract shape is unchanged.
- The en override (1500/2500 ms) is a table lookup, `config.finalize_overrides.get(language)` (entities.py:272). There is no `if language == "en"` branch, so convention 5 and prohibition 13 hold.
- `choose_tier_for_clips` takes the lowest tier across all clips, as the plan requires.
- 33 new tests. Bites 8 and 9 make the tests fail as expected. assess_machine + contract: 237 passed ×3, as declared by the agent (Orchestrator re-runs this in P-006). e2e ×3: `recommended`, en finalize 820–1149 ms.
- **Unplanned addition, accepted:** the `.calibrated` note file (`profile_file + calibrated_note_suffix`) is injected through `routers.py`. It fixes `PUT /machine/tier {tier:null}`, which used to fall back to `below_minimum`.
  - The file is internal to assess_machine. It holds no audio or text, so convention 6 holds, and it adds no field to the contract.
  - Note: the plan did not list this, so record it in the v4 report.
- **Not checked:** the full engine suite and `test_e2e_subtitles_ws`. Making this run is a **prerequisite step of P-006** (full engine suite once with `LT_PACKS_DIR=packs_v4`).
