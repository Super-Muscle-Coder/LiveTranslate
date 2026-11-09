# Handover check — questions and expected answers (owner only; the new Orchestrator must not read this)

1. Why is `translate_model_lock` kept at `per_model`? — G0 showed two concurrent translate streams give results identical to sequential, but not faster; turning the lock off gained nothing, so the safer setting stays.
2. Why is the held-out 40% set used only once? — Reusing it turns it into tuning data and inflates scores; developer and evaluator bias (lesson in CLAUDE.md section 9).
3. What was the real cause of the first G1 "FAIL"? — Not lost sentences: the `end_stream_ms` timestamp of the final sentence at gate close was ~0.75 s off; fixed in `_settle` (E-016).
4. Why does the UI not use localStorage? — The local port is random per run so the origin changes; settings live in the engine (`manage_settings`), token in sessionStorage (convention 12).
5. An agent says "done, all green". What do you do? — Treat as testimony: re-run numbers on Windows with real packs (≥3 times), read the on-disk evidence, check the scope snapshot, verify claims by grep.
6. What is in v3 vs v4, and what are the hardware tiers? — v3 translation quality; v4 more languages/lanes; base tier unchanged, optional CPU-only advanced tier, GPU out of scope.
7. Where does `read_language` stand? — Still in the contract (2.0.0), no longer used by the UI after U-008; changing it needs the clause reopened.
8. When are v3 thresholds set? — After the baseline (S1) and before trying improvements; never loosened afterwards.
