# v3 core decision — envit5 kept (12/11/2026, owner decision)

**Decision (owner, 12/11/2026):** envit5-translation (VietAI, 275M, CT2 int8, greedy) stays the v3 MT core. No further core survey. v3 ships envit5 + E-020 post-processing + glossary (feature; user-supplied entries).

## Evidence
1. **Internal screening (S-013, re-checked by S-015):** no candidate passes S1 (p95 ≤ 1000 ms) and S2 (COMET ≥ +0.010 over v2 in each direction). MADLAD-400-3B: better vi→en COMET, p95 > 1.6 s. NLLB-200-distilled 600M/1.3B: below envit5.
2. **Context (S-014):** previous sentence as forced decoder prefix lowers COMET by 0.03–0.14 and produces empty outputs; dropped.
3. **External research (`research/cpu_core_candidates_vi.md`, 12/11):** envit5 has the best published PhoMT scores among open models (45.47 en→vi, 40.57 vi→en BLEU). quickmt (~190M, CT2) ties on FLORES-200 (different settings). Translation LLMs (Hunyuan-MT-7B, Seed-X-7B, TranslateGemma) are likely better but estimated at 1–10 s/sentence on this CPU; sub-1B LLMs are much weaker. Note: the report's remark that VinAI Translate is banned by licence is outdated (prohibition 5 dropped 11/11); VinAI scores below envit5 anyway. All latency figures there are estimates.
4. **Blind sheet 2 (dev set, 100 fresh sentences, owner = gate grader, Orchestrator second; files in `blind_sheet_2/`):**

| criterion (owner) | en→vi v2 → v3c | vi→en v2 → v3c | pooled Δ | sign test (W/L, one-sided p) |
|---|---|---|---|---|
| Nghia | 4.34 → 4.50 | 4.58 → 4.60 | +0.09 | 6/2, p = 0.145 |
| Tu nhien | 4.12 → 4.14 | 4.62 → 4.56 | −0.02 | 8/8, p = 0.598 |

   Lock A on dev: A2/A3 **pass** (worst −0.06), A5 pass (COMET +0.0033 vi→en, +0.0047 en→vi), A6 pass (p95 ≈ 172–203 ms), **A4 fails**. Orchestrator grades agree in direction (Nghia 5/0, p = 0.031; Tu nhien 6/5). v3c output equals v2 on ~82% of sentences, which caps the pooled gain; A4 is **not** loosened (no loosening after a lock). Report-only: terminology en→vi 3.14 → 4.57 (owner). Ngu canh left blank by agreement (report-only). Grading rule for this sheet: no topic context; each row judged from its own source (supersedes the "previous turns" clause in `eval_protocol.md` §2 for blind sheets).
   Owner repeat consistency: Nghia 26/30, Tu nhien 23/30 identical. Two-grader agreement: Nghia 70% same / 4% ≥2 apart; Tu nhien 65% / 5%.

## Consequence for the v3 goal
On the dev set v3 is a safe, non-inferior improvement (surface errors, terminology), not a significant overall quality gain under A4. This is reported as is. The final gate (S5, test set used once) still applies A2–A5 to v3 vs v2.

## Remaining v3 work
Owner test set (write by 29/11, record 30/11–01/12; hashes only in `test_set_hashes.md`) → Lock B → S5 → P-005 packaging 3.0.0 → CLAUDE.md §7, `.docs` updates.
