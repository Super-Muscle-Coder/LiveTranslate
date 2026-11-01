# Audit E-009g — native_dialogs origin check (Việc A) + engine memory attribution

Orchestrator, 01/11/2026. Verdict: **Đạt** (passed).

## Việc A
Audited earlier (31/10): 63 tests passed in sandbox; Orchestrator mutants E1-E4 caught, E5 equivalent mutant (no behaviour change). Agent: 15 tests red with check removed; desktop e2e 1 passed. Closed.

## Memory work
- `engine/main.py` line 192-194: `os.environ.setdefault("OPENBLAS_NUM_THREADS","1")` placed after stdlib imports only and **before** the first project import (`cross_cutting.process_qos`), so before any numpy import. Named constants, overridable. Correct placement.
- `results/engine/e009g_attribution.md`: phase table with 3 runs (median [min-max], spread <1 %), direct vs inferred attribution marked (Đ/S), the three plan questions answered. Main finding: CTranslate2 `Translator` load ≈ +2.1 GB private but only ≈ +285 MB in working set (model.bin 277 MB).
- A/B decision follows the plan's ≤5 % rule: `CT2_USE_MKL=0` rejected (+28-39 % latency); `OPENBLAS_NUM_THREADS=1` adopted (p95 not worse, median +6-8 % ≈ +7 ms within run-to-run spread, 34/34 identical translations). Note: median +6-8 % is above 5 % on paper; accepted because p95 (the threshold metric) improved and the absolute delta is inside run variance. Re-check if a min-tier machine shows it.
- Effect: commit peak 4128 → 3776 MB; working-set peak unchanged ≈ 1922 MB.
- Engine suite 2150 passed + 37 skipped ×3; check_scope ok (agent). Not re-run by Orchestrator this session.

## Open (chưa kiểm, carried to roadmap)
- Real 8 GB machine under memory pressure; Windows 10; packaged `engine.exe` (confirm no PyInstaller runtime hook imports numpy before `main.py` sets the variable).
- `CT2_USE_MKL=0` stays a documented fallback for owner decision if 8 GB users report pressure (−1.85 GB commit, +28-39 % latency).
